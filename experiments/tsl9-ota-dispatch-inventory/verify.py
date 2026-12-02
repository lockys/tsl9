#!/usr/bin/env python3
"""Inventory the builder's selected opaque slices; do not execute firmware."""
import ast
import hashlib
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[2]
builder = (root / 'scripts/build-v4160-source-candidate.py').read_text()
payload = json.loads((root / 'src/native/tx_candidate/full-image-payload.json').read_text())['ranges'][0]
raw = bytes.fromhex(payload['hex'])
assert (payload['start'], payload['end']) == (0x14056, 0x14c8a)
assert len(raw) == payload['end'] - payload['start']
assert hashlib.sha256(raw).hexdigest() == payload['sha256']
tree = ast.parse(builder)
assignment = next(n for n in ast.walk(tree) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'selected' for t in n.targets))
first = assignment.value.elts[0]
terms = []
def flatten(n):
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
        flatten(n.left); flatten(n.right)
    else:
        terms.append(n)
flatten(first)
checks = {name: (int(lo, 0) if lo else 0, int(hi, 0)) for name, lo, hi in re.findall(r'if (\w+) != raw\[0\]\[(0x[0-9a-f]+|):(0x[0-9a-f]+)\]:', builder)}
# Empty lower bound in the entry comparison means zero.
checks['entry'] = (0, 0x42)
pos = 0
gaps = []
for term in terms:
    if isinstance(term, ast.Name):
        lo, hi = checks[term.id]
        kind = term.id
    else:
        assert isinstance(term, ast.Subscript) and ast.unparse(term.value) == 'raw[0]'
        lo, hi = ast.literal_eval(term.slice.lower), ast.literal_eval(term.slice.upper)
        gaps.append((lo, hi))
        kind = 'opaque'
    assert lo == pos and hi > lo, (kind, hex(pos), hex(lo), hex(hi))
    pos = hi
assert pos == len(raw)
assert gaps == []
print('carrier', hex(payload['start']), hex(payload['end']), len(raw), payload['sha256'])
for lo, hi in gaps:
    print('opaque', hex(payload['start'] + lo), hex(payload['start'] + hi), hi - lo, raw[lo:hi].hex())
print('compiled selected bytes', len(raw) - sum(hi-lo for lo, hi in gaps), 'opaque bytes', sum(hi-lo for lo, hi in gaps))
print('Static builder inventory only; compiled bytes and behavior are not verified by this script.')
