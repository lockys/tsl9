"""Bounded raw LUI + immediately adjacent store survey; not a disassembler."""
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('slot_raw', ROOT / 'experiments/tsl9-slot-4004c-raw-scan/scan.py')
raw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(raw)
SLOT = 0x4004c


def store(data, off):
    if off + 2 > len(data):
        return None
    h = int.from_bytes(data[off:off + 2], 'little')
    if h & 3 == 0 and h >> 13 == 6:  # C.SW, compact registers
        return (8 + ((h >> 7) & 7), 4,
                ((h >> 5) & 1) * 64 + ((h >> 10) & 7) * 8 + ((h >> 6) & 1) * 4, 2)
    if h & 3 != 3 or off + 4 > len(data):
        return None
    w = int.from_bytes(data[off:off + 4], 'little')
    funct = (w >> 12) & 7
    if w & 127 != 0x23 or funct not in (0, 1, 2):
        return None
    imm = ((w >> 25) << 5) | ((w >> 7) & 31)
    return ((w >> 15) & 31, 1 << funct, imm - 4096 if imm & 2048 else imm, 4)


def scan(data, base):
    matches = []
    for off in range(0, len(data) - 3, 2):
        w = int.from_bytes(data[off:off + 4], 'little')
        reg = (w >> 7) & 31
        if w & 127 != 0x37 or not reg:
            continue
        item = store(data, off + 4)
        if item is None or item[0] != reg:
            continue
        address = ((w & 0xfffff000) + item[2]) & 0xffffffff
        if any(((address + i) & 0xffffffff) in range(SLOT, SLOT + 4) for i in range(item[1])):
            matches.append({'lui': hex(base + off), 'store': hex(base + off + 4),
                            'address': hex(address), 'width': item[1],
                            'base_register': reg, 'raw': data[off:off + 4 + item[3]].hex()})
    return matches


def audit(data, base, digest):
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('image digest mismatch')
    return {'sha256': digest, 'range': [hex(base), hex(base + len(data))],
            'candidates': scan(data, base)}


def main():
    print(json.dumps({name: audit((raw.DIR / file).read_bytes(), base, digest)
                      for name, (file, base, digest) in raw.IMAGES.items()}, indent=2))


if __name__ == '__main__':
    main()
