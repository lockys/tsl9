#!/usr/bin/env python3
"""Read existing aggregate objects only; emit JSON to stdout, never modify inputs."""
import hashlib
import json
from pathlib import Path
import re
import runpy

ROOT = Path(__file__).resolve().parents[2]
RUN = HERE_RUN = Path(__file__).resolve().parent / 'run-01'
HERE = Path(__file__).resolve().parent
ELF = runpy.run_path(str(RUN / 'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']
mapping = json.loads((RUN / 'tree/src/compact-layout.json').read_text())
old_dir = ROOT / 'experiments/v4160-a968-prelink-diff/objects'
new_dir = RUN / 'output/baseline/selected/build/source'

def sha(data):
    return hashlib.sha256(data).hexdigest()

def selected(e):
    result = []
    for s in e.sections:
        if not (s['flags'] & 2 and s['size']) or s['type'] == 8 or s['name'] in mapping['exclude_sections']:
            continue
        match = re.search(r'_([0-9a-f]+)$', s['name'])
        start = mapping['exceptions'].get(s['name'])
        if start is None and match:
            start = int(match[1], 16)
        if start is None or not (0x8000 <= start < start + s['size'] <= 0x1ac00):
            continue
        if any(not (start + s['size'] <= lo or start >= hi) for lo, hi in ((0x14056, 0x14c8a), (0x1a69c, 0x1a6a0))):
            raise ValueError('excluded range')
        result.append((start, start + s['size'], s['name']))
    result.sort()
    if len(result) != mapping['expected_sections'] or sum(b-a for a,b,_ in result) != mapping['expected_bytes'] or len({n for _,_,n in result}) != len(result) or any(b > c for (_,b,_),(c,_,_) in zip(result,result[1:])):
        raise ValueError('coverage drift')
    return result

def relocs(e, name):
    return sorted([{'offset': r['offset'], 'type': r['type'], 'symbol': r['symbol']['name'], 'addend': r['addend'], 'symbol_section': ('UND' if r['symbol']['index'] == 0 else e.sections[r['symbol']['index']]['name'] if r['symbol']['index'] < len(e.sections) else hex(r['symbol']['index']))} for r in e.relocations if r['owner'] == name], key=lambda x: (x['offset'], x['type'], x['symbol'], x['addend']))

def section_map(e):
    a = [s for s in e.sections if s['flags'] & 2 and s['size']]
    if len({s['name'] for s in a}) != len(a):
        raise ValueError('duplicate allocated section name')
    return {s['name']: s for s in a}

out = {'pinned_prelink_sha256': mapping['selected_prelink_sha256'], 'modes': {}}
for mode in ('c', 'cpp'):
    fn = 'NOT-FLASHABLE-candidate-aliases-' + mode + '.o'
    oldpath, newpath = old_dir / fn, new_dir / fn
    old, new = ELF(oldpath), ELF(newpath)
    os, ns = selected(old), selected(new)
    def digest(e, seq):
        return sha(b''.join(e.data(e.byname[n]) for _,_,n in seq))
    om, nm = section_map(old), section_map(new)
    differences = []
    for name in sorted(om.keys() | nm.keys()):
        a, b = om.get(name), nm.get(name)
        ab = old.data(a) if a and a['type'] != 8 else None
        bb = new.data(b) if b and b['type'] != 8 else None
        ar, br = relocs(old, name), relocs(new, name)
        if (a and (a['size'], a['type'], a['flags'])) != (b and (b['size'], b['type'], b['flags'])) or ab != bb or ar != br:
            differences.append({'section': name, 'selected': name in {x[2] for x in os} or name in {x[2] for x in ns}, 'baseline_size': a['size'] if a else None, 'actual_size': b['size'] if b else None, 'baseline_type': a['type'] if a else None, 'actual_type': b['type'] if b else None, 'expected_bytes': ab.hex() if ab is not None else None, 'actual_bytes': bb.hex() if bb is not None else None, 'baseline_relocations': ar, 'actual_relocations': br})
    out['modes'][mode] = {'baseline_object_sha256': sha(old.raw), 'actual_object_sha256': sha(new.raw), 'selected_sections': len(os), 'selected_bytes': sum(b-a for a,b,_ in os), 'same_selected_layout': os == ns, 'baseline_selected_sha256': digest(old, os), 'actual_selected_sha256': digest(new, ns), 'baseline_matches_pin': digest(old, os) == mapping['selected_prelink_sha256'], 'actual_matches_pin': digest(new, ns) == mapping['selected_prelink_sha256'], 'allocated_sections_baseline': len(om), 'allocated_sections_actual': len(nm), 'differences': differences}
print(json.dumps(out, indent=2))
