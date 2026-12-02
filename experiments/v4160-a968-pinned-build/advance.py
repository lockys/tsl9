#!/usr/bin/env python3
"""Verify fresh diff, update only the isolated pin, and retry the builder."""
# Disabled until the pin transaction and preflight checks can be made atomic.
# In particular, never mutate the historical run-01 tree.
raise SystemExit('advance disabled: unsafe non-atomic pin update; use no existing run')
import hashlib, json, subprocess, sys
from pathlib import Path
here = Path(__file__).resolve().parent
work = here / 'run-01'
tree = work / 'tree'
old = 'dcd95ced1b18f7621ef0024aa83ba5b04074fc6056e7ae32b679143e33b88cba'
new = 'e3df31f5172384730127d87cf6c613f511c3f534c27ddbbe83b7c781edf7e9b9'
if (work / 'retry.json').exists(): raise SystemExit('retry already exists')
p = subprocess.run([sys.executable, '-B', str(here / 'diagnose.py')], capture_output=True, text=True, check=True)
d = json.loads(p.stdout)
assert d['pinned_prelink_sha256'] == old
for mode in ('c', 'cpp'):
    m = d['modes'][mode]
    assert m['same_selected_layout'] and m['baseline_matches_pin'] and not m['actual_matches_pin']
    assert (m['selected_sections'], m['selected_bytes'], m['baseline_selected_sha256'], m['actual_selected_sha256']) == (6266, 73672, old, new)
    assert m['allocated_sections_baseline'] == m['allocated_sections_actual']
    assert len(m['differences']) == 1
    x = m['differences'][0]
    assert (x['section'], x['selected'], x['baseline_size'], x['actual_size'], x['baseline_type'], x['actual_type'], x['expected_bytes'], x['actual_bytes'], x['baseline_relocations']) == ('.text.tsl9_state_leaf_entry_a968', True, 14, 14, 1, 1, '17150020034595563335a0008280', '37050000034505003335a0008280', [])
    assert x['actual_relocations'] == [dict(offset=0, type=26, symbol='state_byte', addend=0, symbol_section='UND'), dict(offset=4, type=27, symbol='state_byte', addend=0, symbol_section='UND')]
(work / 'verified-diff.json').write_text(p.stdout, encoding='utf-8')
path = tree / 'src/compact-layout.json'
raw = path.read_bytes()
assert raw.count(old.encode()) == 1
old_map = hashlib.sha256(raw).hexdigest()
path.write_bytes(raw.replace(old.encode(), new.encode()))
new_map = hashlib.sha256(path.read_bytes()).hexdigest()
for name in ('build-compact-source-layout.py', 'verify-source-aggregate.py'):
    script = tree / 'scripts' / name
    content = script.read_bytes()
    assert content.count(old_map.encode()) == 1
    script.write_bytes(content.replace(old_map.encode(), new_map.encode()))
attempt = json.loads((work / 'attempt.json').read_text(encoding='utf-8'))
cmd = attempt['command'][:]
cmd[cmd.index('--out') + 1] = str(work / 'retry-output-3')
r = subprocess.run(cmd, cwd=tree, capture_output=True, text=True)
(work / 'retry.json').write_text(json.dumps({'command': cmd, 'returncode': r.returncode, 'stdout': r.stdout, 'stderr': r.stderr, 'mapping_sha256': hashlib.sha256(path.read_bytes()).hexdigest()}, indent=2), encoding='utf-8')
print(r.stdout, r.stderr, 'returncode:', r.returncode)
