"""Static identity and PC-relative handoff checks; not a CPU emulator."""
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
DIGEST = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
START = 0xc776
WINDOW = bytes.fromhex('b7070400fc47411106c6aa851d461385c10d8297b24017050020130545b0410109bf')


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def inspect(image):
    if len(image) != 76800 or sha256(image).hexdigest() != DIGEST:
        raise ValueError('image identity mismatch')
    code = image[START - 0x8000:START - 0x8000 + len(WINDOW)]
    if code != WINDOW:
        raise ValueError('instruction window mismatch')
    # AUIPC a0 at 0xc78c and ADDI a0,a0 at 0xc790.
    auipc = int.from_bytes(code[22:26], 'little')
    addi = int.from_bytes(code[26:30], 'little')
    if (auipc & 0xfff) != 0x517 or (addi & 0xfffff) != 0x50513:
        raise ValueError('unexpected address instructions')
    address = (0xc78c + signed(auipc & 0xfffff000, 32) + signed(addi >> 20, 12)) & 0xffffffff
    # C.J at 0xc796: reconstruct the scattered 12-bit signed displacement.
    jump = int.from_bytes(code[32:34], 'little')
    if jump & 0xe003 != 0xa001:
        raise ValueError('unexpected tail jump')
    imm = (((jump >> 12) & 1) << 11 | ((jump >> 11) & 1) << 4 |
           ((jump >> 9) & 3) << 8 | ((jump >> 8) & 1) << 10 |
           ((jump >> 7) & 1) << 6 | ((jump >> 6) & 1) << 7 |
           ((jump >> 3) & 7) << 1 | ((jump >> 2) & 1) << 5)
    target = (0xc796 + signed(imm, 12)) & 0xffffffff
    return address, target


if __name__ == '__main__':
    addr, target = inspect(IMAGE.read_bytes())
    if (addr, target) != (0x2000c290, 0xc6a8):
        raise SystemExit('unexpected handoff')
    print(f'original 34 bytes verified; a0={addr:#010x}; tail={target:#x}')
