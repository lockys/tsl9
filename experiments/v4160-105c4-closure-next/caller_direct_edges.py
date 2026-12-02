#!/usr/bin/env python3
"""Offline syntactic direct-edge candidates, not instruction discovery."""
import hashlib
from pathlib import Path

BIN = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
TARGETS = frozenset((0x17fd8, 0x17fda, 0x17ffe, 0x18008))


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def decode16(w):
    if w & 3 != 1:
        return None
    f = w >> 13
    if f in (1, 5):
        imm = ((w >> 12 & 1) << 11 | (w >> 11 & 1) << 4 |
               (w >> 9 & 3) << 8 | (w >> 8 & 1) << 10 |
               (w >> 7 & 1) << 6 | (w >> 6 & 1) << 7 |
               (w >> 3 & 7) << 1 | (w >> 2 & 1) << 5)
        return ('c.jal' if f == 1 else 'c.j', signed(imm, 12))
    if f in (6, 7):
        imm = ((w >> 12 & 1) << 8 | (w >> 10 & 3) << 3 |
               (w >> 5 & 3) << 6 | (w >> 3 & 3) << 1 |
               (w >> 2 & 1) << 5)
        return ('c.beqz' if f == 6 else 'c.bnez', signed(imm, 9))
    return None


def decode32(w):
    opcode = w & 0x7f
    if opcode == 0x63 and (w >> 12 & 7) in (0, 1, 4, 5, 6, 7):
        imm = ((w >> 31 & 1) << 12 | (w >> 7 & 1) << 11 |
               (w >> 25 & 0x3f) << 5 | (w >> 8 & 15) << 1)
        return ('b-type', signed(imm, 13))
    if opcode == 0x6f:
        imm = ((w >> 31 & 1) << 20 | (w >> 12 & 255) << 12 |
               (w >> 20 & 1) << 11 | (w >> 21 & 1023) << 1)
        return ('jal', signed(imm, 21))
    return None


def scan(raw, base, targets):
    """Scan each aligned offset; complete encodings only, no linear sweep."""
    if not isinstance(base, int) or not 0 <= base < 2**32 or base & 1:
        raise ValueError('base must be an aligned RV32 address')
    if len(raw) > 2**32 - base:
        raise ValueError('image range exceeds RV32 address space')
    targets = frozenset(targets)
    if any(not isinstance(target, int) or not 0 <= target < 2**32 for target in targets):
        raise ValueError('target must be an RV32 address')
    hits = []
    for off in range(0, len(raw) - 1, 2):
        for size, decoder in ((2, decode16), (4, decode32)):
            if off + size > len(raw):
                continue
            chunk = raw[off:off + size]
            result = decoder(int.from_bytes(chunk, 'little'))
            if result is not None:
                kind, displacement = result
                pc = base + off
                target = (pc + displacement) & 0xffffffff
                if target in targets:
                    hits.append((pc, chunk.hex(), kind, displacement, target))
    return hits


def checked_scan(raw):
    if len(raw) != 76800 or hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError('image identity mismatch')
    return scan(raw, BASE, TARGETS)


def main():
    for pc, data, kind, disp, target in checked_scan(BIN.read_bytes()):
        print(f'{pc:#07x} {data:<8} {kind:<7} ({pc:#x} {disp:+#x}) mod 2^32 = {target:#x}')


if __name__ == '__main__':
    main()
