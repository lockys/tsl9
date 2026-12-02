"""Fixed-window, conditional static facts; not an instruction interpreter."""
import hashlib
from pathlib import Path

BASE = 0x8000
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
IMAGE = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
WINDOWS = {
    0xa7e2: bytes.fromhex('854793f6f60f1377f70f6307f61231ce'),
    0xa84c: bytes.fromhex('63fdd704'),
    0xa8a6: bytes.fromhex('63f3e704'),
    0xa8ec: bytes.fromhex('171700200347075f6305f7009d47e31ff7ee171700200347775d8d47e308f7ee17170020a304f75c'),
}

def signed(v, n):
    return v - (1 << n) if v & (1 << (n - 1)) else v

def branch(w, pc):
    if w & 127 != 0x63:
        raise ValueError('branch opcode')
    imm = ((w >> 31) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 63) << 5) | (((w >> 8) & 15) << 1)
    return ((w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31, pc + signed(imm, 13))

def cb(h, pc):
    if h & 3 != 1 or h >> 13 not in (6, 7):
        raise ValueError('compressed branch opcode')
    imm = (((h >> 12) & 1) << 8) | (((h >> 10) & 3) << 3) | (((h >> 5) & 3) << 6) | (((h >> 3) & 3) << 1) | (((h >> 2) & 1) << 5)
    return (h >> 13, 8 + ((h >> 7) & 7), pc + signed(imm, 9))

def check(data, identity=True):
    if identity and (len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA):
        raise ValueError('image identity')
    for pc, expected in WINDOWS.items():
        if data[pc-BASE:pc-BASE+len(expected)] != expected:
            raise ValueError('window %x' % pc)
    def w(pc): return int.from_bytes(data[pc-BASE:pc-BASE+4], 'little')
    def h(pc): return int.from_bytes(data[pc-BASE:pc-BASE+2], 'little')
    expected = {0xa7ec:(0,12,15,0xa91a), 0xa84c:(7,15,13,0xa8a6),
                0xa8a6:(7,15,14,0xa8ec), 0xa8f4:(0,14,15,0xa8fe),
                0xa8fa:(1,14,15,0xa7f8), 0xa908:(0,14,15,0xa7f8)}
    if any(branch(w(pc), pc) != value for pc, value in expected.items()) or cb(h(0xa7f0),0xa7f0) != (6,12,0xa84c):
        raise ValueError('branch fields')
    for pc, load, address in ((0xa8ec,0xa8f0,0x2000bedc),(0xa8fe,0xa902,0x2000bed5)):
        u, v = w(pc), w(load)
        if (u & 0xfff != 0x717 or v & 0xfffff != 0x74703 or
                (pc + (u & 0xfffff000) + signed(v >> 20,12)) & 0xffffffff != address):
            raise ValueError('load fields')
    u, s = w(0xa90c), w(0xa910)
    offset = signed(((s >> 25) << 5) | ((s >> 7) & 31),12)
    if (u & 0xfff != 0x717 or s & 127 != 0x23 or (s >> 12) & 7 != 0 or
        (s >> 15) & 31 != 14 or (s >> 20) & 31 != 15 or
        (0xa90c + (u & 0xfffff000) + offset) & 0xffffffff != 0x2000bed5 or
        h(0xa8f8) != 0x479d or h(0xa906) != 0x478d):
        raise ValueError('store/value fields')
    return True

def selected_path(a2, a3, a4, bedc_read, bed5_read):
    """Predicate for the selected A7E2 path, with independent load observations."""
    if any(not isinstance(x, int) or not 0 <= x <= 255 for x in (bedc_read, bed5_read)):
        raise ValueError('load observations must be bytes')
    if any(not isinstance(x, int) or not 0 <= x <= 0xffffffff for x in (a2, a3, a4)):
        raise ValueError('registers must be uint32')
    return a2 == 0 and (a3 & 255) <= 1 and (a4 & 255) <= 1 and bedc_read in (1,7) and bed5_read != 3

if __name__ == '__main__':
    check(IMAGE.read_bytes())
    print('fixed windows and selected conditional path checked')
