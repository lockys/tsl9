#!/usr/bin/env python3
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

path = Path(__file__).with_name('probe.py')
spec = importlib.util.spec_from_file_location('ordinary_guard_probe', path)
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
data = p.snapshot()
for name, pin in p.PINS.items():
    if p.hashlib.sha256(data[name]).hexdigest() != pin:
        raise RuntimeError('pin mismatch ' + name)
baseline = p.extract(data)
if baseline['model_complete'] or len(baseline['patterns']) != len(p.PATTERNS):
    raise RuntimeError('incomplete pattern extraction')
# In-memory modifications bypass the outer pin, directly exercise semantic extraction.
cases = [
    (p.CURATED, b"expected.count(old) == 1", b"expected.count(old) != 1", 'unique_adaptation'),
    (p.GENERATOR, b"or len(units) != 125", b"and len(units) != 125", 'inventory_count'),
    (p.CURATED, b"        need(dest.read_bytes() == expected.encode('utf-8'), 'Exact recorded adaptations: ' + item['destination'])\n", b'', 'exact_adaptation'),
    (p.BUILD, b"generated['regions']==S['regions'] and generated['controls']==S['controls']", b"generated['regions']==S['regions'] or generated['controls']==S['controls']", 'generated_inventory'),
]
for file, old, new, label in cases:
    if data[file].count(old) != 1:
        raise RuntimeError('mutation not unique: ' + label)
    changed = dict(data)
    changed[file] = data[file].replace(old, new, 1)
    try:
        p.extract(changed)
    except ValueError as e:
        expected = 'pattern ' + label + ': expected 1, found 0'
        if str(e) != expected:
            raise RuntimeError('wrong diagnostic: ' + str(e))
        print(label + ': ' + str(e))
    else:
        raise RuntimeError('mutation accepted: ' + label)
# Wrap each selected guard without changing its AST; move it past its baseline use.
def line_containing(file, needle):
    lines = data[file].splitlines(keepends=True)
    matches = [line for line in lines if needle in line]
    if len(matches) != 1:
        raise RuntimeError('line not unique: ' + needle.decode())
    return matches[0]

def rejected(file, old, new, reason):
    if data[file].count(old) != 1:
        raise RuntimeError('mutation not unique: ' + reason)
    changed = dict(data)
    changed[file] = data[file].replace(old, new, 1)
    try:
        p.extract(changed)
    except ValueError as e:
        if str(e) != reason:
            raise RuntimeError('wrong diagnostic: ' + str(e) + ' expected ' + reason)
        print(reason)
    else:
        raise RuntimeError('mutation accepted: ' + reason)

for file, needle, reason in [
    (p.CURATED, b"'Pinned original translation unit'", 'scope/order: unit_hash'),
    (p.DERIVER, b'assert hashlib.sha256(FRONTIER', 'deriver scope/order'),
    (p.DERIVER, b'assert len(ops)', 'deriver scope/order'),
    (p.VERIFY, b"'Correct accepted provider version'", 'provider scope/order'),
]:
    line = line_containing(file, needle)
    indent = line[:len(line) - len(line.lstrip())]
    rejected(file, line, indent + b'if False:\n    ' + line, reason)

# Wrap whole ancestor loops, not just the selected statements.
for file, start, end, reason in [
    (p.CURATED, b"    for unit in manifest['native_units']:\n", b"    need(sha(PARSER)", 'unit loop header'),
    (p.CURATED, b"        for old, new in item['replacements']:\n", b"        need(dest.read_bytes()", 'replacement loop header'),
    (p.VERIFY, b"    for mode in ('c','cpp'):\n", b'    return dict(passed=True', 'provider mode loop header'),
    (p.VERIFY, b'        for unit,helper in ', b"        need([candidates[u]['code_bytes']", 'provider loop header'),
]:
    content = data[file]
    begin = content.index(start, content.index(b'def proof(') if file == p.VERIFY else content.index(b'def metadata('))
    finish = content.index(end, begin)
    block = content[begin:finish]
    indent = block[:len(block) - len(block.lstrip())]
    wrapped = indent + b'if False:\n' + b''.join(b'    ' + line for line in block.splitlines(keepends=True))
    rejected(file, block, wrapped, reason)

rejected(p.CURATED, b'for old, new in item[\'replacements\']:',
         b'for new, old in item[\'replacements\']:', 'replacement loop header')
for file, guard, after, reason in [
    (p.CURATED, b"    for unit in manifest['native_units']:\n        need(sha(ROOT / unit['origin_unit']) == unit['origin_unit_sha256'], 'Pinned original translation unit')\n", b'    return manifest\n', 'metadata loop order'),
    (p.DERIVER, line_containing(p.DERIVER, b'assert hashlib.sha256(FRONTIER'), line_containing(p.DERIVER, b'frontier=json.loads'), 'deriver scope/order'),
    (p.DERIVER, line_containing(p.DERIVER, b'assert len(ops)'), line_containing(p.DERIVER, b'entry_PCs='), 'deriver scope/order'),
    (p.VERIFY, line_containing(p.VERIFY, b"'Correct accepted provider version'"), line_containing(p.VERIFY, b"q=H['audit_object']"), 'provider scope/order'),
]:
    if file == p.CURATED:
        # Move the entire loop after the return, preserving a syntactically valid function.
        old = guard + line_containing(file, b"'Unchanged separate ELF reader'") + after
        new = line_containing(file, b"'Unchanged separate ELF reader'") + after + guard
    else:
        old, new = guard + after, after + guard
    rejected(file, old, new, reason)

for opt in ([], ['-O']):
    run = subprocess.run([sys.executable, *opt, '-B', str(path)], capture_output=True, text=True)
    if run.returncode != 1:
        raise RuntimeError('CLI exit mismatch: ' + run.stderr)
    report = json.loads(run.stdout)
    if report['passed'] is not False or report['model_complete'] is not False or report['evidence'] != baseline:
        raise RuntimeError('CLI report mismatch')
if p.snapshot() != data:
    raise RuntimeError('pinned source changed during tests')
print('ok: real-source AST mutations and normal/-O diagnostics')
