#!/usr/bin/env python3
"""Conservative halfword-aligned encoding scan, not a code or reachability oracle."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, END = 0x8000, 0x1ac00
START, STOP = 0x8a56, 0x8b6e  # half-open; START is the legitimate entry


def sx(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n


def scan(data, base=BASE, start=START, stop=STOP):
    if base & 1 or start >= stop:
        raise ValueError('unaligned base or invalid target range')
    hits, indirect = [], []
    for i in range(0, len(data) - 1, 2):
        pc = base + i
        h = int.from_bytes(data[i:i+2], 'little')
        target = None
        kind = None
        if h & 3 != 3:
            f = h >> 13
            if h & 3 == 1 and f in (1, 5):  # RV32 C.JAL / C.J
                imm = ((h >> 12 & 1) << 11 | (h >> 11 & 1) << 4 | (h >> 9 & 3) << 8 | (h >> 8 & 1) << 10 | (h >> 7 & 1) << 6 | (h >> 6 & 1) << 7 | (h >> 3 & 7) << 1 | (h >> 2 & 1) << 5)
                target, kind = pc + sx(imm, 12), 'c.jal' if f == 1 else 'c.j'
            elif h & 3 == 1 and f in (6, 7):
                imm = ((h >> 12 & 1) << 8 | (h >> 10 & 3) << 3 | (h >> 5 & 3) << 6 | (h >> 3 & 3) << 1 | (h >> 2 & 1) << 5)
                target, kind = pc + sx(imm, 9), 'c.beqz' if f == 6 else 'c.bnez'
            elif h & 0xf07f in (0x8002, 0x9002) and (h >> 7 & 31):
                indirect.append({'pc': pc, 'kind': 'c.jr' if not h & 0x1000 else 'c.jalr'})
        elif h & 0x1f != 0x1f and i + 4 <= len(data):
            w = int.from_bytes(data[i:i+4], 'little')
            op = w & 0x7f
            if op == 0x6f:
                imm = ((w >> 31) << 20 | (w >> 21 & 0x3ff) << 1 | (w >> 20 & 1) << 11 | (w >> 12 & 0xff) << 12)
                target, kind = pc + sx(imm, 21), 'jal'
            elif op == 0x63 and (w >> 12 & 7) in (0, 1, 4, 5, 6, 7):
                imm = ((w >> 31) << 12 | (w >> 25 & 0x3f) << 5 | (w >> 8 & 15) << 1 | (w >> 7 & 1) << 11)
                target, kind = pc + sx(imm, 13), 'branch'
            elif op == 0x67 and (w >> 12 & 7) == 0:
                rs1 = w >> 15 & 31
                # Only adjacent AUIPC with matching nonzero destination proves the value
                # on the sequential path; a jump directly to JALR invalidates that premise.
                if i >= 4:
                    prev = int.from_bytes(data[i-4:i], 'little')
                    if prev & 0x7f == 0x17 and rs1 and (prev >> 7 & 31) == rs1:
                        target = ((pc - 4 + (prev & 0xfffff000) + sx(w >> 20, 12)) & 0xffffffff) & ~1
                        kind = 'auipc+jalr (sequential only)'
                indirect.append({'pc': pc, 'kind': 'jalr', 'sequential_pair': target is not None})
        if target is not None:
            target &= 0xffffffff
            if start < target < stop and not start <= pc < stop:
                hits.append({'pc': pc, 'target': target, 'kind': kind})
    return {'external_interior_candidates': hits, 'indirect_encodings': indirect}


def main():
    data = IMAGE.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if len(data) != END - BASE or digest != SHA256:
        raise ValueError('original APP length or SHA-256 mismatch')
    result = scan(data)
    print(json.dumps({'sha256': digest, 'image_range_half_open': [BASE, END],
                      'guard_range_half_open': [START, STOP],
                      'method': 'every halfword; candidate encodings, including data and overlapping instructions',
                      'indirect_unresolved_count': len(result['indirect_encodings']),
                      'safety_proved': False, 'hardware_validated': False, **result}, indent=2))


if __name__ == '__main__':
    main()
