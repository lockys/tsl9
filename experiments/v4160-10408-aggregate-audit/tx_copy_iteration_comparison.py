#!/usr/bin/env python3
"""Compare two original/candidate TX loop iterations with shared synthetic RAM.

Limited RV32I/C decoder, not a complete CPU. Pin inputs via tx_instruction_map.
Assumes normal memory accesses and no external intervention during the segment.
"""
import argparse
import importlib.util
import json
from pathlib import Path

p = Path(__file__).with_name('tx_instruction_map.py')
s = importlib.util.spec_from_file_location('tx_map', p)
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)
MASK = 0xffffffff


def step(blob, registers, memory, candidate):
    r = registers.copy()
    mem = memory.copy()
    events = []
    pc = 0x8b0a
    exit_pc = 0x8b2e if candidate else 0x8b14
    for _ in range(24):
        if pc == exit_pc:
            return 'exit', r, mem, events
        if pc == 0x8b0a and events:
            return 'copy', r, mem, events
        off = pc - m.START
        m.need(0 <= off and off + 2 <= len(blob), 'instruction range')
        h = int.from_bytes(blob[off:off+2], 'little')
        if h & 3 != 3:
            if h == 0x8141:
                r[10] >>= 16
            elif h == 0x0585:
                r[11] = (r[11] + 1) & MASK
            elif h == 0x972a:
                r[14] = (r[14] + r[10]) & MASK
            elif h in (0xb745, 0xbff9):
                # Exact compressed jump words pin the backedge destination.
                pc = 0x8b0a
                continue
            else:
                raise ValueError('unsupported compressed opcode')
            pc += 2
            continue
        m.need(off + 4 <= len(blob), 'truncated instruction')
        w = int.from_bytes(blob[off:off+4], 'little')
        op, rd, fn, a, b = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31
        if op == 0x13 and fn == 1 and w >> 25 == 0:
            r[rd] = (r[a] << b) & MASK
        elif op == 0x13 and fn == 7:
            r[rd] = r[a] & ((w >> 20) & 0xfff)
        elif op == 0x33 and fn == 0 and w >> 25 == 0:
            r[rd] = (r[a] + r[b]) & MASK
        elif op == 3 and fn == 4:
            imm = w >> 20
            imm -= 4096 if imm & 2048 else 0
            address = (r[a] + imm) & MASK
            r[rd] = mem[address]
            events.append(('read', address, r[rd]))
        elif op == 0x23 and fn == 0:
            imm = ((w >> 25) << 5) | ((w >> 7) & 31)
            imm -= 4096 if imm & 2048 else 0
            address, value = (r[a] + imm) & MASK, r[b] & 255
            mem[address] = value
            events.append(('write', address, value))
        elif op == 0x63 and fn in (6, 7):
            imm = ((w >> 31) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 63) << 5) | (((w >> 8) & 15) << 1)
            imm -= 8192 if imm & 4096 else 0
            take = r[a] < r[b] if fn == 6 else r[a] >= r[b]
            pc = (pc + imm) & MASK if take else pc + 4
            continue
        else:
            raise ValueError(f'unsupported opcode {w:08x}')
        r[0] = 0
        pc += 4
    raise ValueError('step limit')


def check(orig, cand):
    cases = 0
    for dst in (0x2000b192, 0xfffffff8):
        for delta in range(-8, 9):
            for index in (0, 1, 7, 0xffff, 0x10000, 0xffff0001):
                for n in (0, 1, 8, 0xffff, 0x10000, 0xffffffff):
                    for value in range(256):
                        source = (dst + 5 + delta - index) & MASK
                        read_at = (source + index) & MASK
                        write_at = (dst + 5 + index) & MASK
                        mem = {read_at: value, write_at: (value ^ 0x55)}
                        # Assignment order makes aliases use one shared byte.
                        r = [0]*32
                        r[8], r[9], r[11], r[14], r[15] = n, source, index, value, dst
                        one = step(orig, r, mem, False)
                        two = step(cand, r, mem, True)
                        m.need(one == two, 'original/candidate iteration mismatch')
                        cases += 1
    return cases


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--receipt', required=True, type=Path)
    a = p.parse_args()
    raw = a.receipt.read_bytes()
    receipt = json.loads(raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8'))
    orig, cand, _ = m.construct(m.BIN.read_bytes(), receipt)
    print(f'PASS: {check(orig, cand)} loop-gate/iteration comparisons with synthetic aliases and wrap')
    print('LIMIT: limited decoder and synthetic ordinary memory; no faults, interrupts, ROM, reachability or hardware')


if __name__ == '__main__':
    main()
