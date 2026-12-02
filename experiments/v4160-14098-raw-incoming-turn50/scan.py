"""Raw little-endian halfword-aligned direct jump pattern inventory, not disassembly."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
TARGET = 0x14098


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def decode(raw, pc):
    """Return (mnemonic, signed displacement, target), or None."""
    h = int.from_bytes(raw[:2], 'little')
    if len(raw) >= 4 and h & 0x7f == 0x6f:
        w = int.from_bytes(raw[:4], 'little')
        imm = ((w >> 31 & 1) << 20 | (w >> 21 & 0x3ff) << 1 |
               (w >> 20 & 1) << 11 | (w >> 12 & 0xff) << 12)
        delta = signed(imm, 21)
        return 'jal', delta, (pc + delta) & 0xffffffff
    if h & 3 == 1 and h >> 13 in (1, 5):
        imm = ((h >> 12 & 1) << 11 | (h >> 11 & 1) << 4 |
               (h >> 9 & 3) << 8 | (h >> 8 & 1) << 10 |
               (h >> 7 & 1) << 6 | (h >> 6 & 1) << 7 |
               (h >> 3 & 7) << 1 | (h >> 2 & 1) << 5)
        delta = signed(imm, 12)
        return ('c.jal' if h >> 13 == 1 else 'c.j'), delta, (pc + delta) & 0xffffffff
    return None


def scan(data, base=BASE, target=TARGET):
    hits = []
    for offset in range(0, len(data) - 1, 2):
        pc = (base + offset) & 0xffffffff
        decoded = decode(data[offset:offset + 4], pc)
        if decoded and decoded[2] == target:
            op, delta, _ = decoded
            width = 4 if op == 'jal' else 2
            hits.append({'offset': offset, 'address': pc, 'raw': data[offset:offset + width].hex(),
                         'op': op, 'displacement': delta, 'target': target,
                         'byte_range': [offset, offset + width - 1]})
    return hits


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(path=REFERENCE, operation=scan):
    before = None
    result = {'passed': False, 'bounded_passed': False}
    try:
        before = digest(path)
        if before != SHA256:
            raise ValueError('reference SHA-256 mismatch')
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != before:
            raise ValueError('reference changed while reading')
        hits = operation(data)
        known = [h for h in hits if h['address'] == 0x1473c and h['op'] == 'c.j']
        if not known:
            raise ValueError('known 0x1473c c.j missing')
        result.update(bounded_passed=True, size=len(data), hits=hits, count=len(hits))
    except Exception as exc:
        result['error'] = f'{type(exc).__name__}: {exc}'
    finally:
        try:
            after = digest(path)
        except Exception as exc:
            after = None
            result['after_error'] = f'{type(exc).__name__}: {exc}'
        result.update(input_before=before, input_after=after)
        if before is None or after != before:
            result['bounded_passed'] = False
            for key in ('size', 'hits', 'count'):
                result.pop(key, None)
            result['integrity_error'] = 'input unavailable or changed'
    return result


def main(argv):
    if argv:
        def reject(_data):
            raise ValueError('unknown arguments: ' + ' '.join(argv))
        result = run(operation=reject)
    else:
        result = run()
    print(json.dumps(result, indent=2))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
