"""Selected RV32/RVC instruction semantics only; not a CPU emulator."""
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
MASK = 0xffffffff


def signed(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n


def fetch(image, pc, size):
    offset = pc - BASE
    if offset < 0 or offset + size > len(image):
        raise ValueError('instruction outside image')
    return int.from_bytes(image[offset:offset + size], 'little')


def decode(image, expected_hash=SHA256):
    """Decode the five selected instructions; alternate hash is for in-memory tests."""
    if sha256(image).hexdigest() != expected_hash:
        raise ValueError('image SHA-256 mismatch')
    w = fetch(image, 0x12d72, 4)
    if w & 0xfff != 0x0ef:  # jal x1
        raise ValueError('expected jal ra')
    j = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    call = (0x12d72 + signed(j, 21)) & MASK

    h = fetch(image, 0x12d76, 2)
    if h & 0xe003 != 0xa001:
        raise ValueError('expected c.j')
    j = (((h >> 12) & 1) << 11 | ((h >> 11) & 1) << 4 | ((h >> 9) & 3) << 8 | ((h >> 8) & 1) << 10 | ((h >> 7) & 1) << 6 | ((h >> 6) & 1) << 7 | ((h >> 3) & 7) << 1 | ((h >> 2) & 1) << 5)
    jump = (0x12d76 + signed(j, 12)) & MASK

    h = fetch(image, 0x12cee, 2)
    if h & 0xef83 != 0x0481:  # c.addi s1, immediate
        raise ValueError('expected c.addi s1')
    increment = signed(((h >> 12) & 1) << 5 | ((h >> 2) & 31), 6)
    w = fetch(image, 0x12cf0, 4)
    if w & 0xfffff != 0x00793:  # addi a5, zero, immediate
        raise ValueError('expected addi a5, zero')
    limit = signed(w >> 20, 12) & MASK
    w = fetch(image, 0x12cf4, 4)
    if w & 0x01fff07f != 0x00f49063:  # bne s1, a5
        raise ValueError('expected bne s1, a5')
    b = ((w >> 31) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 63) << 5) | (((w >> 8) & 15) << 1)
    branch = (0x12cf4 + signed(b, 13)) & MASK
    return {'call': call, 'link': 0x12d76, 'jump': jump, 'increment': increment,
            'limit': limit, 'branch': branch, 'fallthrough': 0x12cf8}


def run(image, s1, expected_hash=SHA256, restored_ra=0x12d76):
    """Apply the selected decoded operations after an assumed return, not the callee."""
    if not isinstance(s1, int) or not 0 <= s1 <= MASK:
        raise ValueError('s1 must be an unsigned 32-bit value')
    d = decode(image, expected_hash)
    if restored_ra != d['link'] or d['jump'] != 0x12cee:
        raise ValueError('execution leaves selected continuation')
    value = (s1 + d['increment']) & MASK
    return {'s1': value, 'a5': d['limit'], 'pc': d['branch'] if value != d['limit'] else d['fallthrough']}


if __name__ == '__main__':
    data = BIN.read_bytes()
    print(decode(data))
    for value in (30, 31, MASK):
        print(hex(value), run(data, value))
