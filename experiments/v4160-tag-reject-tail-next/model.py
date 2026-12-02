"""Bounded decoder for [0x16c6c, 0x16c72), not an ABI or CPU emulator."""
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
START = 0x16c6c
WINDOW = bytes.fromhex('91473e858280')
MASK = 0xffffffff


def load_window(image):
    if len(image) != 76800 or sha256(image).hexdigest() != PIN:
        raise ValueError('image identity mismatch')
    code = image[START-0x8000:START-0x8000+len(WINDOW)]
    if code != WINDOW:
        raise ValueError('tail bytes mismatch')
    return code


def run(code, registers):
    """Execute exactly C.LI, C.MV and C.JR; return state and jump target.

    Word wrapping is modeled, but memory, alignment, traps and callee behavior
    are not. Supported encodings intentionally exclude x0 HINTs. The instruction
    bytes are synthetic unless checked by load_window.
    """
    if len(code) != 6 or len(registers) != 32 or any(type(v) is not int or v < 0 or v > MASK for v in registers) or registers[0] != 0:
        raise ValueError('invalid code or registers')
    r = list(registers)
    i = int.from_bytes(code[0:2], 'little')
    rd = (i >> 7) & 31
    if i & 0xe003 != 0x4001 or not rd:
        raise ValueError('expected c.li')
    imm = ((i >> 2) & 31) | ((i >> 7) & 32)
    r[rd] = (imm - (64 if imm & 32 else 0)) & MASK
    i = int.from_bytes(code[2:4], 'little')
    rd, rs2 = (i >> 7) & 31, (i >> 2) & 31
    if i & 0xf003 != 0x8002 or not rd or not rs2:
        raise ValueError('expected c.mv')
    r[rd] = r[rs2]
    i = int.from_bytes(code[4:6], 'little')
    rs1 = (i >> 7) & 31
    if i & 0xf07f != 0x8002 or not rs1:
        raise ValueError('expected c.jr')
    return r, r[rs1] & ~1
