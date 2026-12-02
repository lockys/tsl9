#!/usr/bin/env python3
"""Offline raw RV32 direct-transfer inventory; not a code-boundary or reachability proof."""
import argparse
import hashlib
import json
from pathlib import Path

BASE = 0x8000
SIZE = 76800
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
TARGET = 0x8a56
KNOWN = (0x8368, 0x841c, 0x9be0, 0x135a8, 0x13b30, 0x13b80, 0x13c2e, 0x13eac, 0x14738)

def sign(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value

def transfer(data, offset):
    pc = BASE + offset
    h = int.from_bytes(data[offset:offset + 2], 'little')
    if h & 3 == 1 and h >> 13 in (1, 5):
        imm = ((h >> 12 & 1) << 11 | (h >> 11 & 1) << 4 | (h >> 9 & 3) << 8 |
               (h >> 8 & 1) << 10 | (h >> 7 & 1) << 6 | (h >> 6 & 1) << 7 |
               (h >> 3 & 7) << 1 | (h >> 2 & 1) << 5)
        return pc + sign(imm, 12), 'c.jal' if h >> 13 == 1 else 'c.j'
    if h & 3 == 3 and offset + 4 <= len(data):
        w = int.from_bytes(data[offset:offset + 4], 'little')
        if w & 0x7f == 0x6f:
            imm = ((w >> 31) << 20 | (w >> 21 & 0x3ff) << 1 |
                   (w >> 20 & 1) << 11 | (w >> 12 & 0xff) << 12)
            return pc + sign(imm, 21), 'jal rd=%d' % ((w >> 7) & 31)
    return None

def inventory(data):
    return [(BASE + off, t[1]) for off in range(0, len(data) - 1, 2)
            if (t := transfer(data, off)) and t[0] == TARGET]

def verify(data):
    if len(data) != SIZE or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('reference image size or SHA-256 mismatch')
    hits = inventory(data)
    if not set(KNOWN).issubset({pc for pc, _ in hits}):
        raise ValueError('known callsite missing')
    return {'sha256': SHA, 'base': hex(BASE), 'size': SIZE,
            'raw_halfword_hits': [{'pc': hex(pc), 'kind': kind} for pc, kind in hits],
            'windows': {hex(pc): data[pc-BASE-16:pc-BASE+4].hex() for pc in KNOWN},
            'scope': 'All halfword offsets; C.J/C.JAL and JAL only, includes data and overlapping instructions; excludes indirect and AUIPC/JALR.',
            'executed_target': False}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('image', type=Path)
    print(json.dumps(verify(p.parse_args().image.read_bytes()), indent=2))

if __name__ == '__main__':
    main()
