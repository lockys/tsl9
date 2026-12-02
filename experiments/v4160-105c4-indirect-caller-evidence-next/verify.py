#!/usr/bin/env python3
"""Offline pinned-window verifier. This is not a disassembler or emulator."""
import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
BASE = 0x8000
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
# Hand-selected half-open instruction windows, not a discovery algorithm.
WINDOWS = {
    0x105c4: '034535007115133515008280',
    0x107c6: '011122cc2a843a8526ca06ce2ec6b284829605cd83470400b245850793f7f70f63f9b7002300f400f2406244d24405618280230004000145ef70ffa06244f2402685d24405616ff01ff423000400e9bf',
    0x1083c: '4111aa872e8522c406c682972a8411cd0145ef70ff9b81461306007d814517050000130565f6ef803f8c2285b240224441018280',
    0x10944: '411122c4aa852a8417050000130585c706c6eff07fee2dc197b7ff1f83c7c765a1cf03474400834754008346740022075d8f834764001307870c2285a207d58f93168700420741832183558f9387870c2312e40013978700c207c183a183d98f2313f40083478400b240e5072304f400224441016f200005b240224441018280',
    0x10bbe: '6ff09fc0411122c4970600009386869a2a840946a9451385611406c6eff0dfbe22872244b240970600009386069e0d46a945138571144101e1b7',
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_at(data, pc, size):
    off = pc - BASE
    require(pc % 2 == 0 and off >= 0 and size > 0 and off + size <= len(data), 'bad PC/length')
    return data[off:off + size]


def signed(x, width):
    return x - (1 << width) if x & (1 << (width - 1)) else x


def edge(data, pc):
    """Decode only direct JAL, B-type, C.J, C.BEQZ/BNEZ in selected windows."""
    h = int.from_bytes(read_at(data, pc, 2), 'little')
    if h & 3 != 3:
        f = (h >> 13) & 7
        require(h & 3 == 1 and f in (5, 6, 7), 'not supported compressed edge')
        if f == 5:
            v = ((h >> 12 & 1) << 11 | (h >> 11 & 1) << 4 | (h >> 9 & 3) << 8 |
                 (h >> 8 & 1) << 10 | (h >> 7 & 1) << 6 | (h >> 6 & 1) << 7 |
                 (h >> 3 & 7) << 1 | (h >> 2 & 1) << 5)
            return ('cj', 0, (pc + signed(v, 12)) & 0xffffffff)
        v = ((h >> 12 & 1) << 8 | (h >> 10 & 3) << 3 | (h >> 5 & 3) << 6 |
             (h >> 3 & 3) << 1 | (h >> 2 & 1) << 5)
        return ('cb', f, (pc + signed(v, 9)) & 0xffffffff)
    w = int.from_bytes(read_at(data, pc, 4), 'little')
    if w & 0x7f == 0x6f:
        v = ((w >> 31 & 1) << 20 | (w >> 12 & 255) << 12 |
             (w >> 20 & 1) << 11 | (w >> 21 & 1023) << 1)
        return ('jal', (w >> 7) & 31, (pc + signed(v, 21)) & 0xffffffff)
    require(w & 0x7f == 0x63, 'not supported edge')
    v = ((w >> 31 & 1) << 12 | (w >> 7 & 1) << 11 |
         (w >> 25 & 63) << 5 | (w >> 8 & 15) << 1)
    return ('b', (w >> 12) & 7, (pc + signed(v, 13)) & 0xffffffff)


EDGES = {
    0x107d8: ('cb', 6, 0x10810), 0x107e6: ('b', 7, 0x107f8),
    0x107fe: ('jal', 1, 0x820c), 0x1080c: ('jal', 0, 0x1074c),
    0x10814: ('cj', 0, 0x107ee), 0x1084a: ('cb', 6, 0x10866),
    0x1084e: ('jal', 1, 0x820c), 0x10862: ('jal', 1, 0x9124),
    0x10956: ('jal', 1, 0x1083c), 0x1095a: ('cb', 6, 0x109bc),
    0x10964: ('cb', 6, 0x109bc), 0x109b8: ('jal', 0, 0x12a08),
    0x10bbe: ('jal', 0, 0x107c6), 0x10bda: ('jal', 1, 0x107c6),
    0x10bf6: ('cj', 0, 0x10bbe),
}


def pair(data, pc):
    u = int.from_bytes(read_at(data, pc, 4), 'little')
    i = int.from_bytes(read_at(data, pc + 4, 4), 'little')
    rd = u >> 7 & 31
    require(u & 127 == 0x17 and i & 0x707f == 0x13 and rd and
            i >> 7 & 31 == rd and i >> 15 & 31 == rd, 'bad AUIPC/ADDI')
    return rd, (pc + signed(u & 0xfffff000, 32) + signed(i >> 20, 12)) & 0xffffffff


def verify_windows(data):
    for pc, expected in WINDOWS.items():
        b = bytes.fromhex(expected)
        require(read_at(data, pc, len(b)) == b, 'window mismatch at %#x' % pc)
    for pc, expected in EDGES.items():
        require(edge(data, pc) == expected, 'edge mismatch at %#x' % pc)
    for pc, expected in ((0x1094c, (10, 0x105c4)), (0x10bc6, (13, 0x1056e)),
                         (0x10be4, (13, 0x105c4)), (0x1085a, (10, 0x107c0))):
        require(pair(data, pc) == expected, 'pair mismatch at %#x' % pc)


def verify(data):
    require(len(data) == 76800, 'BIN length mismatch')
    require(hashlib.sha256(data).hexdigest() == SHA, 'BIN hash mismatch')
    verify_windows(data)


def main():
    data = (Path(sys.argv[1]) if len(sys.argv) == 2 else BIN).read_bytes()
    require(len(sys.argv) <= 2, 'usage: verify.py [BIN]')
    verify(data)
    print('OK: pinned BIN, 5 exact windows, 15 direct edges, 4 address pairs; indirect targets not resolved globally')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as exc:
        print('FAIL:', exc, file=sys.stderr)
        sys.exit(1)
