#!/usr/bin/env python3
"""Audit compact address selection before link; not a placement acceptance gate.

The four special 10-byte input sections are evaluated at their expected
six-byte output size solely to identify overlapping address ranges. No claim
is made that relaxation will actually produce those bytes or sizes.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import runpy

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('caller', HERE / 'test_caller_leaf_placement.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
MAP_HASH = 'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b'
LEAVES = {'.leaf_d190': 0xd190, '.leaf_d754': 0xd754, '.leaf_f992': 0xf992,
          '.text.tsl9_state_leaf_entry_10408': 0x10408}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--eight', required=True, type=Path)
    args = p.parse_args()
    image = base.BIN.read_bytes()
    base.need(hashlib.sha256(image).hexdigest() == base.BIN_HASH, 'BIN identity')
    path = base.ROOT / 'src/compact-layout.json'
    raw = path.read_bytes()
    base.need(hashlib.sha256(raw).hexdigest() == MAP_HASH, 'compact map identity')
    mapping = json.loads(raw)
    elf = runpy.run_path(str(args.eight / 'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']
    for lang in ('c', 'cpp'):
        obj = elf(args.eight / 'aggregate' / f'NOT-FLASHABLE-candidate-aliases-{lang}.o')
        rows = []
        for section in obj.sections:
            name = section['name']
            if not (section['flags'] & 2 and section['size']) or section['type'] == 8 or name in mapping['exclude_sections']:
                continue
            match = re.search(r'_([0-9a-f]+)$', name)
            start = mapping['exceptions'].get(name, int(match[1], 16) if match else None)
            if start is None or not 0x8000 <= start < start + section['size'] <= 0x1ac00:
                continue
            if any(not (start + section['size'] <= lo or start >= hi) for lo, hi in ((0x14056, 0x14c8a), (0x1a69c, 0x1a6a0))):
                continue
            rows.append((start, start + section['size'], name))
        rows.sort()
        base.need(len(rows) == mapping['expected_sections'] == 6266 and
                  sum(end-start for start,end,_ in rows) == 73688, 'raw selection count/size')
        base.need(len({name for _,_,name in rows}) == len(rows), 'duplicate selected names')
        overlaps = [(a, b) for a, b in zip(rows, rows[1:]) if a[1] > b[0]]
        base.need(len(overlaps) == 4 and {left[2] for left, _ in overlaps} == set(LEAVES), 'unexpected raw overlaps')
        for left, right in overlaps:
            start, end, name = left
            base.need(start == LEAVES[name] and end - start == 10 and right[0] == start + 6, 'overlap shape')
        logical = [(start, start + (6 if name in LEAVES else end-start), name) for start,end,name in rows]
        base.need(sum(end-start for start,end,_ in logical) == mapping['expected_bytes'] == 73672 and
                  all(left[1] <= right[0] for left,right in zip(logical,logical[1:])), 'logical range overlap')
        print(f'PASS {lang}: 6266 sections, raw 73688 bytes, 4 expected-size overlaps; conditional 73672 bytes nonoverlapping')
        for left, right in overlaps:
            print(f'  {left[2]} at {left[0]:#x} ends {left[1]:#x}, next {right[2]} starts {right[0]:#x}')
    print('LIMIT: post-relax six-byte sizes assumed, not linked, no proof of bytes or full-image acceptance')


if __name__ == '__main__':
    main()
