"""Offline reference/evidence consistency check, not a decoder or emulator."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
EVIDENCE = ROOT / 'analysis/settings-state-inputs-2026-10-25/evidence.json'
BIN_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
EVIDENCE_SHA = 'e747ee3a288bc424015e5291b2aa7c37f73d334141b4b426bad63e2d6025f5d0'
WINDOW_SHA = '383cbc9eae250608fdac8c51e0402fd3f79cd8fa031bbe6d21fc8ddd3a0d111c'
BASE, START, END = 0x8000, 0xcf96, 0xd048


def bounded(path, limit):
    with path.open('rb') as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError('input too large')
    return data


def verify(image, raw):
    if len(image) != 76800 or hashlib.sha256(image).hexdigest() != BIN_SHA:
        raise ValueError('BIN identity mismatch')
    if hashlib.sha256(raw).hexdigest() != EVIDENCE_SHA:
        raise ValueError('evidence identity mismatch')
    window = image[START - BASE:END - BASE]
    if len(window) != 178 or hashlib.sha256(window).hexdigest() != WINDOW_SHA:
        raise ValueError('window mismatch')
    evidence = json.loads(raw)
    if (evidence['nominal_image_base'] != BASE or evidence['firmware_sha256'] != BIN_SHA
            or evidence['firmware'] != BIN.relative_to(ROOT).as_posix()):
        raise ValueError('evidence metadata mismatch')
    functions = [f for f in evidence['selected_functions'] if f['name'] == 'tsl9_feature_external_cf96']
    if len(functions) != 1:
        raise ValueError('function mismatch')
    if functions[0].get('start') != START or functions[0].get('end') != END:
        raise ValueError('function boundaries mismatch')
    rows = functions[0]['operations']
    if any(not START <= row['addr'] < END for row in rows):
        raise ValueError('row starts outside window')
    if len(rows) != 54:
        raise ValueError('row count mismatch')
    pc = START
    for row in rows:
        encoded = bytes.fromhex(row['bytes'])
        if row['addr'] != pc or row['size'] not in (2, 4) or len(encoded) != row['size']:
            raise ValueError('noncontiguous or invalid row')
        if image[pc - BASE:pc - BASE + len(encoded)] != encoded:
            raise ValueError('row bytes mismatch')
        pc += len(encoded)
    if pc != END:
        raise ValueError('boundary mismatch')
    return len(rows), len(window)


def main():
    count, size = verify(bounded(BIN, 76800), bounded(EVIDENCE, 1024 * 1024))
    print(f'OK: {count} recorded rows, {size} bytes, 0x{START:x}..0x{END:x} (exclusive)')
    print('INCOMPLETE: byte/evidence consistency only; not pure-C or full BIN acceptance')
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
