"""Pinned selected-instruction model, not an independent CPU emulator."""
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
START = 0x12d4c
END = 0x12d76  # exclusive: stop at the call, not its return
SELECTED = bytes.fromhex('0347e100 93075005 e31df7f8 83a7c904 4808 3146 2c00 8297 93076005 4808 230df100 a30f0100 eff07fc9')
MASK = 0xffffffff


def u32(value):
    if not isinstance(value, int) or not 0 <= value <= MASK:
        raise ValueError('expected unsigned 32-bit value')
    return value


def verify(image, expected_hash=SHA256):
    if sha256(image).hexdigest() != expected_hash:
        raise ValueError('image SHA-256 mismatch')
    if image[START - BASE:END - BASE] != SELECTED:
        raise ValueError('selected instruction bytes mismatch')


def run(image, registers, memory, provider, expected_hash=SHA256):
    """Return synthetic state; provider(regs, memory) mutates post-call state in place.

    Memory is a mapping of 32-bit addresses to bytes; missing reads fail closed.
    Provider writes are opaque, not included in the ordered instruction-write ledger.
    """
    verify(image, expected_hash)
    r = {name: u32(value) for name, value in registers.items()}
    for name in ('sp', 's3', 'a0', 'a1', 'a2', 'a4', 'a5', 'ra'):
        if name not in r:
            raise ValueError('missing register ' + name)
    mem = {u32(addr): value for addr, value in memory.items()}
    if any(not isinstance(v, int) or not 0 <= v <= 255 for v in mem.values()):
        raise ValueError('memory values must be bytes')

    def read(addr, size):
        try:
            return sum(mem[(addr + i) & MASK] << (8 * i) for i in range(size))
        except KeyError as exc:
            raise ValueError('unmapped memory read') from exc

    writes = []
    r['a4'] = read((r['sp'] + 14) & MASK, 1)
    r['a5'] = 85
    if r['a4'] != r['a5']:
        return {'pc': 0x12cee, 'registers': r, 'memory': mem, 'writes': writes, 'provider_call': None}
    r['a5'] = read((r['s3'] + 76) & MASK, 4)
    r['a0'] = (r['sp'] + 20) & MASK
    r['a2'] = 12
    r['a1'] = (r['sp'] + 8) & MASK
    target = r['a5'] & ~1
    r['ra'] = 0x12d64
    call = {'target': target, 'registers': r.copy()}
    provider(r, mem)
    # No ABI-preservation assumptions: validate the entire supplied state.
    for name in ('sp', 's3', 'a0', 'a1', 'a2', 'a4', 'a5', 'ra'):
        if name not in r:
            raise ValueError('missing register ' + name)
    for value in r.values():
        u32(value)
    for addr, value in mem.items():
        u32(addr)
        if not isinstance(value, int) or not 0 <= value <= 255:
            raise ValueError('memory values must be bytes')
    r['a5'] = 86
    r['a0'] = (r['sp'] + 20) & MASK
    for offset, value, pc in ((26, 86, 0x12d6a), (31, 0, 0x12d6e)):
        addr = (r['sp'] + offset) & MASK
        mem[addr] = value
        writes.append((pc, addr, value))
    r['ra'] = 0x12d76
    return {'pc': 0x12a08, 'registers': r, 'memory': mem, 'writes': writes, 'provider_call': call}


if __name__ == '__main__':
    image = BIN.read_bytes()
    verify(image)
    print('SHA-256:', sha256(image).hexdigest())
    print('selected bytes:', SELECTED.hex())
    print('verified selected window 0x12d4c..0x12d76 (exclusive)')
