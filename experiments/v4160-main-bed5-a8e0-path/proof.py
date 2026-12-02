"""Fixed-window static proof; not an instruction interpreter."""
import hashlib
from pathlib import Path

IMAGE = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
WINDOWS = {
    0xa7d2: bytes.fromhex('9386f4ff1307f4ff171600200346a66f854793f6f60f1377f70f6307f61231ce'),
    0xa84c: bytes.fromhex('63fdd7049716002083c6566863fee706'),
    0xa8d4: bytes.fromhex('8947e381f6f2094517170020a30cf75e'),
}

def signed(x, n):
    return x - (1 << n) if x & (1 << (n - 1)) else x

def branch(w, pc):
    if w & 127 != 99:
        raise ValueError('not branch')
    imm = ((w >> 31) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 63) << 5) | (((w >> 8) & 15) << 1)
    return ((w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31, pc + signed(imm, 13))

def check(data, identity=True):
    if identity and (len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA):
        raise ValueError('image identity')
    for pc, window in WINDOWS.items():
        if data[pc-BASE:pc-BASE+len(window)] != window:
            raise ValueError('window %x' % pc)
    def w(pc): return int.from_bytes(data[pc-BASE:pc-BASE+4], 'little')
    def addr_i(pc):
        return (pc + (w(pc) & 0xfffff000) + signed(w(pc+4) >> 20, 12)) & 0xffffffff
    store = w(0xa8e0)
    imm = signed(((store >> 25) << 5) | ((store >> 7) & 31), 12)
    facts = [branch(w(0xa7ec), 0xa7ec) == (0, 12, 15, 0xa91a),
             branch(w(0xa84c), 0xa84c) == (7, 15, 13, 0xa8a6),
             branch(w(0xa858), 0xa858) == (7, 15, 14, 0xa8d4),
             branch(w(0xa8d6), 0xa8d6) == (0, 13, 15, 0xa7f8),
             addr_i(0xa7da) == 0x2000bed4, addr_i(0xa850) == 0x2000bed5,
             store & 0x7f == 0x23, (store >> 12) & 7 == 0,
             (store >> 15) & 31 == 14, (store >> 20) & 31 == 15,
             (0xa8dc + (w(0xa8dc) & 0xfffff000) + imm) & 0xffffffff == 0x2000bed5]
    if not all(facts):
        raise ValueError('field mismatch')
    return True

def selected_path(s1, s0, beda, bed5):
    """Predicate on values at A7D2 and the two respective loads, not reachability."""
    if not (0 <= s1 <= 0xffffffff and 0 <= s0 <= 0xffffffff and 0 <= beda <= 255 and 0 <= bed5 <= 255):
        raise ValueError('input range')
    return beda == 0 and ((s1 - 1) & 255) > 1 and ((s0 - 1) & 255) <= 1 and bed5 != 2

if __name__ == '__main__':
    check(IMAGE.read_bytes())
    print('fixed windows verified; conditional A8E0 stores byte 2')
