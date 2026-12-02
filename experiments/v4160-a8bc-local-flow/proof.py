"""Bounded static evidence for the normal 0xa7d2 -> 0xa8bc path, not whole-program CFG."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
EXPECTED_HASH = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
# Exact instruction bytes, including all instructions in each straight-line segment.
SEGMENTS = {
    0xa7d2: '9386f4ff1307f4ff171600200346a66f854793f6f60f1377f70f6307f61231ce',
    0xa84c: '63fdd704',
    0xa8a6: '63f3e704171700200347b762e303f7f4054517170020a30ef760',
}

def check_segments(data):
    for pc, expected in SEGMENTS.items():
        actual = data[pc - 0x8000:pc - 0x8000 + len(bytes.fromhex(expected))]
        if actual != bytes.fromhex(expected):
            raise ValueError(f'instruction mismatch at {pc:#x}')

def branch(data, pc):
    word = int.from_bytes(data[pc - 0x8000:pc - 0x8000 + 4], 'little')
    if word & 0x7f != 0x63:
        raise ValueError('not a branch')
    immediate = (((word >> 31) & 1) << 12 | ((word >> 7) & 1) << 11 |
                 ((word >> 25) & 0x3f) << 5 | ((word >> 8) & 15) << 1)
    if immediate & 0x1000:
        immediate -= 0x2000
    return ((word >> 12) & 7, (word >> 15) & 31, (word >> 20) & 31, pc + immediate)

def compressed_zero_branch(data, pc):
    h = int.from_bytes(data[pc - 0x8000:pc - 0x8000 + 2], 'little')
    if h & 3 != 1 or h >> 13 != 6:
        raise ValueError('not compressed beqz')
    imm = ((h >> 12 & 1) << 8 | (h >> 10 & 3) << 3 | (h >> 5 & 3) << 6 |
           (h >> 3 & 3) << 1 | (h >> 2 & 1) << 5)
    if imm & 0x100:
        imm -= 0x200
    return (8 + (h >> 7 & 7), pc + imm)

def effective_address(data, pc, store):
    hi = int.from_bytes(data[pc - 0x8000:pc - 0x8000 + 4], 'little')
    lo = int.from_bytes(data[pc - 0x8000 + 4:pc - 0x8000 + 8], 'little')
    upper = hi & 0xfffff000
    if upper & 0x80000000:
        upper -= 0x100000000
    imm = ((lo >> 25) << 5 | ((lo >> 7) & 31)) if store else lo >> 20
    if imm & 0x800:
        imm -= 0x1000
    return (pc + upper + imm) & 0xffffffff

def verify(data):
    if hashlib.sha256(data).hexdigest() != EXPECTED_HASH:
        raise ValueError('firmware SHA-256 mismatch')
    check_segments(data)
    branches = {pc: branch(data, pc) for pc in (0xa7ec, 0xa84c, 0xa8a6, 0xa8b2)}
    expected = {0xa7ec: (0, 12, 15, 0xa91a), 0xa84c: (7, 15, 13, 0xa8a6),
                0xa8a6: (7, 15, 14, 0xa8ec), 0xa8b2: (0, 14, 15, 0xa7f8)}
    if branches != expected or compressed_zero_branch(data, 0xa7f0) != (12, 0xa84c):
        raise ValueError('branch decoding mismatch')
    # a7e2 sets a5=1. Branches preserve it; a84c branches when a3<=1;
    # a8a6 falls through when a4>1, and a8b2 falls through if byte != 1.
    # No instruction on those segments writes a5 before the store.
    addresses = (effective_address(data, 0xa7da, False),
                 effective_address(data, 0xa8aa, False),
                 effective_address(data, 0xa8b8, True))
    if addresses != (0x2000bed4, 0x2000bed5, 0x2000bed5):
        raise ValueError('address calculation mismatch')
    return 'firmware bytes, branch fields and addresses match; remaining path interpretation is manual'

if __name__ == '__main__':
    print(verify(BIN.read_bytes()))
