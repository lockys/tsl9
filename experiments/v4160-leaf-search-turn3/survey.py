#!/usr/bin/env python3
"""Bounded source-annotation and pinned-BIN survey; never execute target code."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
PATTERN = re.compile(r'/\* Original ([0-9A-Fa-f]+)\.\.([0-9A-Fa-f]+) \*/\s*REGION void (\w+)')


def scan():
    data = BIN.read_bytes()
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('reference BIN identity mismatch')
    rows = []
    annotations = 0
    for path in sorted((ROOT / 'src/native').rglob('*.c')):
        text = path.read_text(encoding='utf-8')
        for m in PATTERN.finditer(text):
            a, end = int(m[1], 16), int(m[2], 16)
            annotations += 1
            if not (0x8000 <= a < end <= 0x8000 + len(data)):
                continue
            raw = data[a-0x8000:end-0x8000]
            if not (4 <= len(raw) <= 16 and raw[-2:] == b'\x82\x80'):
                continue
            h = int.from_bytes(raw[:2], 'little')
            w = int.from_bytes(raw[:4], 'little')
            kind = None
            if h & 0xef83 == 0x4501:
                kind = 'compressed-li-a0-prefix'
            elif w & 0x000fffff == 0x00054503:
                kind = 'lbu-a0-from-a0-prefix'
            if kind:
                rows.append({'start': hex(a), 'end': hex(end), 'bytes': raw.hex(),
                             'source': str(path.relative_to(ROOT)), 'symbol': m[3], 'pattern': kind})
    return {'reference_sha256': SHA, 'linear_base_assumed': '0x8000',
            'annotations_examined': annotations, 'hits': rows,
            'shortlist': [], 'passed': False}


def main():
    try:
        print(json.dumps(scan(), indent=2))
    except Exception as exc:
        print(json.dumps({'passed': False, 'error': str(exc)}))
    return 1


if __name__ == '__main__':
    sys.exit(main())
