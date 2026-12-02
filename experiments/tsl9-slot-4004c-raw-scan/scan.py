"""Offline halfword-aligned raw-pattern survey, not a control-flow disassembler."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs'
IMAGES = {
    'BOOT': ('ID-2580-V1.0.00-decoded.bin', 0x1000, '650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb'),
    'APP': ('ID-2966-V4.1.60-decoded.bin', 0x8000, '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
}
SLOT = 0x4004c


def loads(data, off):
    """Decode only RV32 LW and C.LW operands, or return None."""
    if off + 2 > len(data):
        return None
    h = int.from_bytes(data[off:off+2], 'little')
    if h & 3 == 0 and h >> 13 == 2:
        return (8 + ((h >> 7) & 7), 8 + ((h >> 2) & 7),
                ((h >> 5) & 1) * 64 + ((h >> 10) & 7) * 8 + ((h >> 6) & 1) * 4, 2)
    if h & 3 == 3 and off + 4 <= len(data):
        w = int.from_bytes(data[off:off+4], 'little')
        if w & 127 == 3 and (w >> 12) & 7 == 2:
            imm = w >> 20
            return ((w >> 15) & 31, (w >> 7) & 31, imm - 4096 if imm & 2048 else imm, 4)
    return None


def scan(data, base):
    matches = []
    # Every halfword, including data and the second half of 32-bit instructions.
    for off in range(0, len(data) - 3, 2):
        w = int.from_bytes(data[off:off+4], 'little')
        if w & 127 != 0x37:
            continue
        reg = (w >> 7) & 31
        if not reg:
            continue
        upper = w & 0xfffff000
        # At most 16 bytes between LUI end and the load; intermediate state is unknown.
        for pos in range(off + 4, min(off + 22, len(data) - 1), 2):
            item = loads(data, pos)
            if item and item[0] == reg and (upper + item[2]) & 0xffffffff == SLOT:
                matches.append({'lui': hex(base + off), 'load': hex(base + pos),
                                'base_register': reg, 'loaded_register': item[1],
                                'gap_bytes': pos - off - 4,
                                'raw': data[off:pos + item[3]].hex()})
    return matches


def pinned(data, expected):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('image digest mismatch')
    return data


def main():
    report = {}
    for name, (file, base, digest) in IMAGES.items():
        data = pinned((DIR / file).read_bytes(), digest)
        report[name] = {'sha256': digest, 'range': [hex(base), hex(base + len(data))],
                        'candidates': scan(data, base)}
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
