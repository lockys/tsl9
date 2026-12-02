"""Bounded static check of one predecessor path to the 81ee byte writer."""
import hashlib
from pathlib import Path

IMAGE = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
WINDOWS = {
    0xa7e2: bytes.fromhex('854793f6f60f1377f70f6307f61231ce'),
    0xa84c: bytes.fromhex('63fdd704'),
    0xa8a6: bytes.fromhex('63f3e704171700200347b762e303f7f4054517170020a30ef760'),
}

def signed(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n

def branch(word, pc):
    if word & 0x7f != 0x63:
        raise ValueError('not branch')
    imm = ((word >> 31) << 12) | (((word >> 7) & 1) << 11) | (((word >> 25) & 63) << 5) | (((word >> 8) & 15) << 1)
    return ((word >> 12) & 7, (word >> 15) & 31, (word >> 20) & 31, pc + signed(imm, 13))

def compressed_branch(h, pc):
    if h & 3 != 1 or h >> 13 not in (6, 7):
        raise ValueError('not compressed branch')
    imm = (((h >> 12) & 1) << 8) | (((h >> 10) & 3) << 3) | (((h >> 5) & 3) << 6) | (((h >> 3) & 3) << 1) | (((h >> 2) & 1) << 5)
    return (h >> 13, 8 + ((h >> 7) & 7), pc + signed(imm, 9))

def check(data, identity=True):
    if identity and (len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA):
        raise ValueError('image identity mismatch')
    for pc, expected in WINDOWS.items():
        if data[pc-BASE:pc-BASE+len(expected)] != expected:
            raise ValueError('window mismatch at %x' % pc)
    def word(pc): return int.from_bytes(data[pc-BASE:pc-BASE+4], 'little')
    def half(pc): return int.from_bytes(data[pc-BASE:pc-BASE+2], 'little')
    checks = [branch(word(0xa7ec), 0xa7ec) == (0, 12, 15, 0xa91a),
              compressed_branch(half(0xa7f0), 0xa7f0) == (6, 12, 0xa84c),
              branch(word(0xa84c), 0xa84c) == (7, 15, 13, 0xa8a6),
              branch(word(0xa8a6), 0xa8a6) == (7, 15, 14, 0xa8ec),
              branch(word(0xa8b2), 0xa8b2) == (0, 14, 15, 0xa7f8)]
    u, s = word(0xa8b8), word(0xa8bc)
    imm = signed(((s >> 25) << 5) | ((s >> 7) & 31), 12)
    checks += [u & 0xfff == 0x717, u >> 12 == 0x20001,
               s & 0x7f == 0x23, (s >> 12) & 7 == 0,
               (s >> 15) & 31 == 14, (s >> 20) & 31 == 15,
               (0xa8b8 + (u & 0xfffff000) + imm) & 0xffffffff == 0x2000bed5]
    if not all(checks):
        raise ValueError('decoded field mismatch')
    return 'selected path: a5=1, store byte 1 at 0x2000bed5'

if __name__ == '__main__':
    print(check(IMAGE.read_bytes()))
