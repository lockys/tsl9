#!/usr/bin/env python3
"""Bounded inventory of explicit carriers against the fixed original APP."""
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('carrier_audit', ROOT / 'scripts/audit-explicit-carriers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
image_path = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
image = image_path.read_bytes()
if len(image) != 0x12c00 or hashlib.sha256(image).hexdigest() != '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667':
    raise ValueError('fixed original APP mismatch')
records = [r for r in audit.load_records() if r[2].startswith(audit.SOURCE + ':')]
if len(records) != 31 or sum(len(r[1]) for r in records) != 121:
    raise ValueError('explicit carrier inventory changed')
result = []
for start, data, _ in sorted(records):
    if image[start-0x8000:start-0x8000+len(data)] != data:
        raise ValueError(f'original mismatch at {start:#x}')
    result.append({'start': f'{start:#x}', 'end_exclusive': f'{start+len(data):#x}',
                   'classification': 'partial-relative-jump-table' if start == 0x1a6a0 else 'no-established-target-table-evidence'})
if [r['start'] for r in result if r['classification'] == 'partial-relative-jump-table'] != ['0x1a6a0']:
    raise ValueError('table carrier missing')
print(json.dumps({'scope': '31 explicit C carriers only; lack of evidence is not proof of non-table',
                  'original_sha256': hashlib.sha256(image).hexdigest(), 'carriers': result}, indent=2))
