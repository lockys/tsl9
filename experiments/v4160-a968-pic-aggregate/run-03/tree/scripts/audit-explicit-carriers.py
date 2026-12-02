#!/usr/bin/env python3
"""Audit explicitly labelled opaque carriers, not all original-derived APP bytes."""
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE, END = 0x8000, 0x1ac00
IMAGE_SHA = '28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89'
SOURCE = 'src/native/receive/opaque_allowed_gaps.c'
PAYLOAD = 'src/native/tx_candidate/full-image-payload.json'
PATTERN = re.compile(r'TSL9_OPAQUE_LINKAGE const uint8_t tsl9_opaque_gap_([0-9a-f]{8})\[(\d+)\]\s*__attribute__\(\(used, aligned\(1\), section\("\.rodata\.tsl9_opaque_gap_\1"\)\)\)\s*=\s*\{([^}]*)\};')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def validate(image, records):
    if len(image) != END - BASE or digest(image) != IMAGE_SHA:
        raise ValueError('candidate size or SHA-256 mismatch')
    if len(records) != 32:
        raise ValueError('carrier count mismatch')
    cursor = BASE
    result = []
    for start, data, source in sorted(records):
        end = start + len(data)
        if start < cursor or not BASE <= start < end <= END:
            raise ValueError('overlap or out-of-range carrier')
        if image[start - BASE:end - BASE] != data:
            raise ValueError('carrier differs from candidate')
        result.append({'start': f'0x{start:x}', 'end_exclusive': f'0x{end:x}',
                       'length': len(data), 'source': source, 'sha256': digest(data)})
        cursor = end
    if sum(len(x[1]) for x in records) != 125:
        raise ValueError('carrier coverage mismatch')
    return result


def load_records():
    source = (ROOT / SOURCE).read_bytes()
    manifest_bytes = (ROOT / 'src/source-build-manifest.json').read_bytes()
    if digest(manifest_bytes) != '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739':
        raise ValueError('build manifest changed')
    manifest = json.loads(manifest_bytes)
    entries = [x for x in manifest['files'] if x['destination'] == SOURCE]
    if len(entries) != 1 or digest(source) != entries[0]['sha256']:
        raise ValueError('opaque source differs from build manifest')
    text = source.decode('ascii')
    matches = list(PATTERN.finditer(text))
    if len(matches) != 31 or text.count('TSL9_OPAQUE_LINKAGE const uint8_t') != len(matches):
        raise ValueError('unparsed or missing opaque declarations')
    records = []
    for match in matches:
        tokens = match[3].strip().split(',')
        if not all(re.fullmatch(r'\s*0x[0-9a-fA-F]{2}\s*', x) for x in tokens):
            raise ValueError('invalid opaque initializer')
        data = bytes(int(x, 16) for x in tokens)
        if len(data) != int(match[2]):
            raise ValueError('opaque initializer size mismatch')
        records.append((int(match[1], 16), data, SOURCE + ':' + match[1]))
    payload = json.loads((ROOT / PAYLOAD).read_text(encoding='utf-8'))
    if payload['schema'] != 'tsl9-v4160-opaque-payload-v1' or [(x['start'], x['end']) for x in payload['ranges']] != [(0x14056, 0x14c8a), (0x1a69c, 0x1a6a0)]:
        raise ValueError('unexpected payload layout')
    for item in payload['ranges']:
        data = bytes.fromhex(item['hex'])
        if len(data) != item['end'] - item['start'] or digest(data) != item['sha256']:
            raise ValueError('payload contamination')
    item = payload['ranges'][1]
    records.append((item['start'], bytes.fromhex(item['hex']), PAYLOAD + ':ranges[1]'))
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path, help='complete 76800-byte candidate; never written')
    args = parser.parse_args()
    records = validate(args.candidate.read_bytes(), load_records())
    print(json.dumps({'scope': 'explicit carriers only; not exhaustive original-byte provenance',
                      'candidate_sha256': IMAGE_SHA, 'ranges': records,
                      'bytes': sum(x['length'] for x in records),
                      'hardware_validated': False, 'flashable_proved': False}, indent=2))


if __name__ == '__main__':
    main()
