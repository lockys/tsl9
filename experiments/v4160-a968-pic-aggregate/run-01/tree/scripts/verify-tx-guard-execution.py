#!/usr/bin/env python3
"""Execute only the pinned TX entry/first-gate bytes, offline (not an emulator)."""
import argparse
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('tx_attribution', ROOT / 'scripts/attribute-tx-window.py')
attr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(attr)
MASK = 0xffffffff
START, STOP = 0x8a56, {0x8a82, 0x8a96, 0x8b6c}
# Exact instruction encodings form an allowlist, not a general RV32 interpreter.
OPS = {
    bytes.fromhex('9307f040'): ('li',), bytes.fromhex('63e9d710'): ('guard',),
    bytes.fromhex('0111'): ('sp',), bytes.fromhex('22cc'): ('store', 8, 24),
    bytes.fromhex('26ca'): ('store', 9, 20), bytes.fromhex('4ac8'): ('store', 18, 16),
    bytes.fromhex('4ec6'): ('store', 19, 12), bytes.fromhex('06ce'): ('store', 1, 28),
    bytes.fromhex('03d76109'): ('load',), bytes.fromhex('2a89'): ('move', 18, 10),
    bytes.fromhex('3684'): ('move', 8, 13), bytes.fromhex('b284'): ('move', 9, 12),
    bytes.fromhex('ae89'): ('move', 19, 11), bytes.fromhex('6310a702'): ('bne',),
    bytes.fromhex('c167'): ('lui',), bytes.fromhex('f917'): ('addi',),
    bytes.fromhex('630cf700'): ('beq', 14), bytes.fromhex('638ca700'): ('beq', 10),
}


def execute(code, regs, handle, entry=START, limit=32, return_on_guard=False):
    """Return registers, write trace and exit PC; only a mapped 16-bit load exists."""
    if len(code) != 280 or len(regs) != 32 or not 0 <= handle <= 0xffff:
        raise ValueError('invalid input')
    if entry not in (START, 0x8a7e) or not isinstance(limit, int) or limit < 1:
        raise ValueError('invalid entry or budget')
    if any(not isinstance(v, int) or not 0 <= v <= MASK for v in regs):
        raise ValueError('invalid register')
    r = list(regs); r[0] = 0
    pc, writes, trace = entry, [], []
    for _ in range(limit):
        if pc in STOP and not (return_on_guard and pc == 0x8b6c):
            return {'pc': pc, 'registers': r, 'writes': writes, 'trace': trace}
        if pc == 0x8b6c and return_on_guard:
            if bytes(code[pc-START:pc-START+2]) != bytes.fromhex('8280'):
                raise ValueError('unsupported return instruction')
            trace.append(pc)
            return {'pc': r[1] & ~1, 'registers': r, 'writes': writes,
                    'trace': trace, 'returned': True}
        off = pc - START
        if off < 0 or off + 2 > len(code):
            raise ValueError('fetch outside window')
        n = 4 if code[off] & 3 == 3 else 2
        insn = bytes(code[off:off+n])
        op = OPS.get(insn)
        if len(insn) != n or op is None:
            raise ValueError('unsupported instruction')
        trace.append(pc); next_pc = pc + n
        kind = op[0]
        if kind == 'li': r[15] = 1039
        elif kind == 'guard':
            if r[15] < r[13]: next_pc = 0x8b6c
        elif kind == 'sp': r[2] = (r[2] - 32) & MASK
        elif kind == 'store': writes.append(((r[2] + op[2]) & MASK, 4, r[op[1]]))
        elif kind == 'load': r[14] = handle
        elif kind == 'move': r[op[1]] = r[op[2]]
        elif kind == 'bne':
            if r[14] != r[10]: next_pc = 0x8a96
        elif kind == 'lui': r[15] = 0x10000
        elif kind == 'addi': r[15] = (r[15] - 2) & MASK
        elif kind == 'beq':
            if r[op[1]] == r[15]: next_pc = 0x8a96
        else: raise ValueError('unsupported operation')
        pc = next_pc
    if pc in STOP and not (return_on_guard and pc == 0x8b6c):
        return {'pc': pc, 'registers': r, 'writes': writes, 'trace': trace}
    raise ValueError('instruction budget exhausted')


def verify(reference, native):
    attr.attribute(reference, native)  # pins both complete 280-byte windows
    count = 0
    for length in (0, 1038, 1039, 1040, 0x7fffffff, 0x80000000, MASK):
        for context in (0, 1, 0xfffd, 0xfffe, 0xffff, 0x10000, 0x7fffffff, 0x80000000, MASK):
            for handle in (0, 1, 0xfffd, 0xfffe, 0xffff):
                regs = [0] * 32
                regs[1:4] = [0x12345678, 0x20, 0xfffffff0]
                regs[8:14] = [8, 9, context, 11, 12, length]
                a, b = execute(reference, regs, handle), execute(native, regs, handle)
                if a != b: raise ValueError('legal entry state mismatch')
                expected = 0x8b6c if length > 1039 else (0x8a82 if handle == context and handle != 0xfffe else 0x8a96)
                if a['pc'] != expected or (length > 1039 and a['writes']):
                    raise ValueError('guard outcome mismatch')
                if length > 1039:
                    ar = execute(reference, regs, handle, return_on_guard=True)
                    br = execute(native, regs, handle, return_on_guard=True)
                    if (ar != br or ar['pc'] != (regs[1] & ~1) or
                            ar['registers'][10] != context or ar['writes'] or
                            ar['trace'] != a['trace'] + [0x8b6c]):
                        raise ValueError('guard return mismatch')
                count += 1
    regs = [0] * 32; regs[14] = regs[15] = 0xfffe
    a = execute(reference, regs, 0, entry=0x8a7e)
    b = execute(native, regs, 0, entry=0x8a7e)
    if (a['pc'], b['pc']) != (0x8a96, 0x8a82):
        raise ValueError('interior counterexample missing')
    return {'passed': True, 'legal_cases': count, 'interior_reference_pc': hex(a['pc']),
            'interior_native_pc': hex(b['pc']), 'bounded_prefix_only': True, 'overlength_guard_return_checked': True,
            'full_behavior_proved': False, 'hardware_validated': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reference', type=Path, required=True)
    p.add_argument('--native', type=Path, required=True)
    args = p.parse_args()
    print(json.dumps(verify(attr.window(args.reference), attr.window(args.native)), indent=2))


if __name__ == '__main__': main()
