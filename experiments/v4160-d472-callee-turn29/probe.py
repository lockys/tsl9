#!/usr/bin/env python3
"""Bounded static RV32 decoding of local reference bytes; no target execution."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REF = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = 'src/native/receive/state_leaf_reads.c'
REF_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SOURCE_SHA = '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487'
MARKER = b'/* Original D472..D47C */\nREGION void tsl9_state_leaf_entry_d472(void)'
BASE, CALL, ENTRY = 0x8000, 0x146c2, 0xd472
MASK = 0xffffffff


def require(ok, message):
    if not ok:
        raise ValueError(message)


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def decode(data, pc):
    require(len(data) >= 2, 'truncated instruction')
    h = int.from_bytes(data[:2], 'little')
    length = 4 if h & 3 == 3 else 2
    require(len(data) >= length, 'truncated instruction')
    w = int.from_bytes(data[:length], 'little')
    result = {'pc': pc, 'raw': data[:length].hex(), 'length': length}
    if length == 2:
        require(h & 0xf07f == 0x8002 and (h >> 7 & 31) != 0, 'unsupported compressed instruction')
        result.update(op='c.jr', rs1=h >> 7 & 31)
    elif w & 127 == 0x17:
        result.update(op='auipc', rd=w >> 7 & 31, immediate=signed(w & 0xfffff000, 32))
    elif w & 127 == 3 and w >> 12 & 7 == 5:
        result.update(op='lhu', rd=w >> 7 & 31, rs1=w >> 15 & 31, immediate=signed(w >> 20, 12))
    elif w & 127 == 0x6f:
        imm = (w >> 31 << 20) | ((w >> 12 & 255) << 12) | ((w >> 20 & 1) << 11) | ((w >> 21 & 1023) << 1)
        imm = signed(imm, 21)
        result.update(op='jal', rd=w >> 7 & 31, immediate=imm, target=(pc + imm) & MASK, return_pc=(pc + 4) & MASK)
    else:
        raise ValueError('unsupported instruction')
    return result


def c_jr_target(rs1):
    return (rs1 & MASK) & ~1


def analyze(ref):
    def at(pc):
        offset = pc - BASE
        require(0 <= offset and offset + 2 <= len(ref), 'outside image')
        return decode(ref[offset:offset + 4], pc)

    call = at(CALL)
    a, load, jump = at(ENTRY), at(ENTRY + 4), at(ENTRY + 8)
    require((call['op'], call['rd'], call['target'], call['return_pc']) == ('jal', 1, ENTRY, 0x146c6), 'call contract mismatch')
    require((a['op'], a['rd'], a['immediate']) == ('auipc', 10, 0x1ffff000), 'auipc contract mismatch')
    require((load['op'], load['rd'], load['rs1'], load['immediate']) == ('lhu', 10, 10, -1296), 'lhu contract mismatch')
    require((jump['op'], jump['rs1']) == ('c.jr', 1), 'c.jr contract mismatch')
    address = (a['pc'] + a['immediate'] + load['immediate']) & MASK
    require(address == 0x2000bf62, 'address mismatch')
    return {'call': call, 'instructions': [a, load, jump], 'end_exclusive': ENTRY + 10,
            'lhu_address': address, 'memory_content': 'unknown; not dereferenced',
            'c_jr_target': '(x1 + 0) & 0xfffffffe',
            'conditional_target_if_x1_is_call_link': c_jr_target(call['return_pc']),
            'reachability': 'unproven'}


def evaluate(root=ROOT):
    result = {'passed': False, 'checks_passed': False, 'evidence': None}
    try:
        ref = (root / REF).read_bytes()
        source = (root / SOURCE).read_bytes()
        require(len(ref) == 76800 and hashlib.sha256(ref).hexdigest() == REF_SHA, 'reference identity drift')
        require(hashlib.sha256(source).hexdigest() == SOURCE_SHA, 'source identity drift')
        require(source.count(MARKER) == 1, 'source marker mismatch')
        evidence = analyze(ref)
        require((root / REF).read_bytes() == ref, 'reference changed during analysis')
        require((root / SOURCE).read_bytes() == source, 'source changed during analysis')
        result.update(checks_passed=True, evidence=evidence)
    except (OSError, ValueError, KeyError) as error:
        result['error'] = str(error)
    return result


def main():
    print(json.dumps(evaluate(), indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
