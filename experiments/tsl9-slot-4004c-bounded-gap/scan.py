"""Raw bounded LUI/store pattern survey, not control-flow analysis."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('adjacent', ROOT / 'experiments/tsl9-slot-4004c-adjacent-store/scan.py')
adjacent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adjacent)
MAX_GAP = 3


def safe_gap(data, off, base_reg):
    """Accept only C.NOP or a well-formed ADDI that cannot overwrite base."""
    if off + 2 > len(data):
        return 0
    h = int.from_bytes(data[off:off + 2], 'little')
    if h == 0x0001:
        return 2
    if h & 3 != 3 or off + 4 > len(data):
        return 0
    w = int.from_bytes(data[off:off + 4], 'little')
    rd = (w >> 7) & 31
    if w & 0x707f == 0x13 and rd != base_reg:
        return 4
    return 0


def scan(data, base):
    matches = []
    for off in range(0, len(data) - 3, 2):
        w = int.from_bytes(data[off:off + 4], 'little')
        reg = (w >> 7) & 31
        if w & 127 != 0x37 or not reg:
            continue
        pos = off + 4
        for gap in range(MAX_GAP + 1):
            item = adjacent.store(data, pos)
            if item is not None and item[0] == reg:
                address = ((w & 0xfffff000) + item[2]) & 0xffffffff
                if any(((address + i) & 0xffffffff) in range(adjacent.SLOT, adjacent.SLOT + 4)
                       for i in range(item[1])):
                    matches.append({'lui': hex(base + off), 'store': hex(base + pos),
                                    'gap_instructions': gap, 'address': hex(address),
                                    'width': item[1], 'base_register': reg,
                                    'raw': data[off:pos + item[3]].hex()})
            if gap == MAX_GAP:
                break
            size = safe_gap(data, pos, reg)
            if not size:
                break
            pos += size
    return matches


def audit(data, base, digest):
    # Reuse the existing digest check; do not treat its adjacent result as this scan.
    import hashlib
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('image digest mismatch')
    return {'sha256': digest, 'range': [hex(base), hex(base + len(data))],
            'candidates': scan(data, base)}


def main():
    print(json.dumps({name: audit((adjacent.raw.DIR / file).read_bytes(), base, digest)
                      for name, (file, base, digest) in adjacent.raw.IMAGES.items()}, indent=2))


if __name__ == '__main__':
    main()
