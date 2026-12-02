#!/usr/bin/env python3
"""Static field verification; no execution of candidate or target."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
C = HERE / 'candidate.c'
INPUTS = (BIN, C, Path(__file__).resolve(), HERE / 'test_verify.py', HERE / 'README.md')
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
C_PIN = '9ee3ed3bc0bd9e64596160232631c76917d30df04c4a80bc8a997a425b1f77e5'

def need(ok, message):
    if not ok:
        raise ValueError(message)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def snapshot():
    result = {}
    for p in INPUTS:
        try:
            b = p.read_bytes()
            result[str(p.relative_to(ROOT))] = {'size': len(b), 'sha256': digest(b)}
        except Exception as exc:
            result[str(p)] = {'error': str(exc)}
    return result

def sx(x, n):
    return x - (1 << n) if x & (1 << (n - 1)) else x

def decode(data, pc):
    i = pc - 0x8000
    need(i >= 0 and i + 2 <= len(data), 'bounds')
    h = int.from_bytes(data[i:i+2], 'little')
    if h & 3 != 3:
        if h & 0xe003 == 0xc001:
            imm = ((h >> 12 & 1) << 8) | ((h >> 10 & 3) << 3) | ((h >> 5 & 3) << 6) | ((h >> 3 & 3) << 1) | ((h >> 2 & 1) << 5)
            return ('beqz', 8 + (h >> 7 & 7), pc + sx(imm, 9), 2)
        if h & 0xe003 == 0xa001:
            imm = ((h >> 12 & 1) << 11) | ((h >> 11 & 1) << 4) | ((h >> 9 & 3) << 8) | ((h >> 8 & 1) << 10) | ((h >> 7 & 1) << 6) | ((h >> 6 & 1) << 7) | ((h >> 3 & 7) << 1) | ((h >> 2 & 1) << 5)
            return ('j', pc + sx(imm, 12), 2)
        if h & 0xe003 == 0x4001:
            return ('li', h >> 7 & 31, sx(((h >> 12 & 1) << 5) | (h >> 2 & 31), 6), 2)
        if h & 0xf003 == 0x8002 and not (h >> 12 & 1):
            return ('mv', h >> 7 & 31, h >> 2 & 31, 2)
        raise ValueError('unsupported compressed')
    need(i + 4 <= len(data), 'truncated')
    w = int.from_bytes(data[i:i+4], 'little')
    op, rd, f, rs1 = w & 127, w >> 7 & 31, w >> 12 & 7, w >> 15 & 31
    if op == 0x17:
        return ('auipc', rd, sx(w & 0xfffff000, 32), 4)
    if op == 0x13 and f == 0:
        return ('addi', rd, rs1, sx(w >> 20, 12), 4)
    if op == 0x6f:
        imm = ((w >> 31) << 20) | ((w >> 12 & 255) << 12) | ((w >> 20 & 1) << 11) | ((w >> 21 & 1023) << 1)
        return ('jal', rd, pc + sx(imm, 21), 4)
    raise ValueError('unsupported word')

EXPECTED = [(0x140f8, ('auipc',10,0,4)), (0x140fc, ('addi',10,10,-368,4)),
 (0x14100, ('jal',1,0x90b0,4)), (0x14104, ('jal',1,0x81aa,4)),
 (0x14108, ('beqz',10,0x14114,2)), (0x1410a, ('li',10,0,2)),
 (0x1410c, ('jal',1,0x9ef0,4)), (0x14110, ('jal',1,0xe20c,4)),
 (0x14114, ('li',12,1,2)), (0x14116, ('addi',11,0,174,4)),
 (0x1411a, ('mv',10,9,2)), (0x1411c, ('jal',1,0x13f66,4)),
 (0x14120, ('j',0x14098,2))]

def instructions(data):
    for pc, expected in EXPECTED:
        actual = decode(data, pc)
        need(actual == expected, 'decode %x: %r != %r' % (pc, actual, expected))

def guard(data):
    need(not re.search(rb'\\\r?\n', data), 'C line splice')
    need(digest(data) == C_PIN, 'candidate content/structure mismatch')

def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    before = snapshot()
    errors, checks = [], []
    try:
        need(not argv, 'unknown arguments')
        data = BIN.read_bytes()
        need(len(data) == 76800 and digest(data) == PIN, 'BIN identity')
        instructions(data)
        checks.append('pinned BIN and decoded fields/targets')
        for pc, expected in EXPECTED:
            mutated = bytearray(data)
            mutated[pc - 0x8000] ^= 4
            try:
                instructions(mutated)
            except ValueError:
                continue
            raise ValueError('decoder accepted mutation at %x' % pc)
        checks.append('direct decoder mutations')
        c = C.read_bytes()
        guard(c)
        for old, new in ((b'uint32_t phase, s1', b'uint32_t phase, s2'), (b'return_81aa != 0u', b'return_81aa == 0u'), (b'0x13f88', b'0x13f89')):
            need(old in c, 'control anchor')
            try:
                guard(c.replace(old, new, 1))
            except ValueError:
                continue
            raise ValueError('candidate mutation accepted')
        checks.append('candidate exact content and mutation controls')
    except Exception as exc:
        errors.append('%s: %s' % (type(exc).__name__, exc))
    finally:
        after = snapshot()
        if before != after:
            errors.append('inputs changed')
        if any('error' in v for v in list(before.values()) + list(after.values())):
            errors.append('snapshot failure')
        print(json.dumps({'passed': False, 'local_checks_passed': not errors, 'checks': checks, 'errors': errors, 'snapshots': {'before': before, 'after': after}, 'python_optimized': bool(sys.flags.optimize)}, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
