"""Derive a bounded byte-only CF96 projection from pinned local inputs.

This diagnostic writes JSON to stdout only; it does not decode instructions or
prove the source evidence's provenance. Exit 2 means partial inspection only.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
EVIDENCE = ROOT / 'analysis/settings-state-inputs-2026-10-25/evidence.json'
BIN_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
EVIDENCE_SHA = 'e747ee3a288bc424015e5291b2aa7c37f73d334141b4b426bad63e2d6025f5d0'
WINDOW_SHA = '383cbc9eae250608fdac8c51e0402fd3f79cd8fa031bbe6d21fc8ddd3a0d111c'
BASE, START, END = 0x8000, 0xcf96, 0xd048
NAME = 'tsl9_feature_external_cf96'


def bounded(path, limit):
    with path.open('rb') as f:
        result = f.read(limit + 1)
    if len(result) > limit:
        raise ValueError('input too large')
    return result


def digest(data):
    return hashlib.sha256(data).hexdigest()


def project(image, raw):
    if len(image) != 76800 or digest(image) != BIN_SHA:
        raise ValueError('BIN identity mismatch')
    if digest(raw) != EVIDENCE_SHA:
        raise ValueError('evidence identity mismatch')
    if digest(image[START-BASE:END-BASE]) != WINDOW_SHA:
        raise ValueError('window identity mismatch')
    evidence = json.loads(raw)
    if (evidence['nominal_image_base'] != BASE or evidence['firmware_sha256'] != BIN_SHA
            or evidence['firmware'] != BIN.relative_to(ROOT).as_posix()):
        raise ValueError('metadata mismatch')
    functions = [f for f in evidence['selected_functions'] if f['name'] == NAME]
    if len(functions) != 1 or (functions[0]['start'], functions[0]['end']) != (START, END):
        raise ValueError('function mismatch')
    rows = functions[0]['operations']
    if len(rows) != 54:
        raise ValueError('row count mismatch')
    pc = START
    projected = []
    for row in rows:
        encoded = bytes.fromhex(row['bytes'])
        if row['addr'] != pc or row['size'] not in (2, 4) or len(encoded) != row['size']:
            raise ValueError('row structure mismatch')
        if image[pc-BASE:pc-BASE+len(encoded)] != encoded:
            raise ValueError('row bytes mismatch')
        projected.append({'addr': pc, 'size': len(encoded), 'bytes': encoded.hex()})
        pc += len(encoded)
    if pc != END:
        raise ValueError('boundary mismatch')
    return {'schema': 'cf96-byte-projection-v1', 'source_evidence_sha256': EVIDENCE_SHA,
            'firmware_sha256': BIN_SHA, 'window_sha256': WINDOW_SHA,
            'base': BASE, 'function': NAME, 'start': START, 'end': END,
            'rows': projected}


def main():
    if len(sys.argv) != 1:
        print('usage: project.py', file=sys.stderr)
        return 1
    result = project(bounded(BIN, 76800), bounded(EVIDENCE, 1024 * 1024))
    sys.stdout.write(json.dumps(result, sort_keys=True, separators=(',', ':')) + '\n')
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
