#!/usr/bin/env python3
"""Non-executing, bounded AST evidence; never approve a guard or split."""
import ast
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'src/native/receive/state_leaf_reads.c'
ORIGIN = 'experiments/tsl9-state-callbacks/src/state_leaf_reads.v1.c'
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
MAN = 'src/source-manifest.json'
GUARD = 'scripts/verify-curated-source.py'
SOURCE_HASH = '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487'
PINS = {SRC: SOURCE_HASH, ORIGIN: SOURCE_HASH,
        BIN: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
        MAN: '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
        GUARD: '1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832'}

def need(value, message):
    if not value:
        raise ValueError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def snapshot():
    data = {}
    for p in PINS:
        try:
            data[p] = (ROOT / p).read_bytes()
        except FileNotFoundError:
            data[p] = 'missing'
        except OSError:
            data[p] = 'read-error'
    return data

def shape(node):
    return ast.dump(node, include_attributes=False)

def statements(nodes, templates, label):
    positions = []
    for text in templates:
        target = shape(ast.parse(text).body[0])
        found = [i for i, node in enumerate(nodes) if shape(node) == target]
        need(len(found) == 1, label + ': missing or duplicate exact statement')
        positions.append(found[0])
    need(positions == sorted(positions) and len(set(positions)) == len(positions), label + ': order')
    return positions

def loop(nodes, header, label):
    template = ast.parse(header + '\n    pass').body[0]
    found = [n for n in nodes if isinstance(n, ast.For) and shape(n.target) == shape(template.target)
             and shape(n.iter) == shape(template.iter) and not n.orelse and n.type_comment is None]
    need(len(found) == 1, label + ': loop')
    return found[0]

def policy(source):
    tree = ast.parse(source)
    funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'metadata']
    need(len(funcs) == 1, 'metadata function')
    body = funcs[0].body
    files = loop(body, "for item in manifest['files']:", 'files')
    units = loop(body, "for unit in manifest['native_units']:", 'units')
    repl = loop(files.body, "for old, new in item['replacements']:", 'replacements')
    f = files.body
    pos = statements(f, ["origin, dest = ROOT / item['origin'], ROOT / item['destination']",
        "need(sha(origin) == item['origin_sha256'] and sha(dest) == item['sha256'], 'Source hash: ' + item['destination'])",
        "expected = origin.read_text(encoding='utf-8').replace('\\r\\n', '\\n').rstrip() + '\\n'",
        "need(dest.read_bytes() == expected.encode('utf-8'), 'Exact recorded adaptations: ' + item['destination'])"], 'file policy')
    need(pos[2] < f.index(repl) < pos[3], 'replacement ordering')
    statements(repl.body, ["need(expected.count(old) == 1, 'Unique recorded source adaptation')", 'expected = expected.replace(old, new)'], 'replacement policy')
    statements(units.body, ["need(sha(ROOT / unit['origin_unit']) == unit['origin_unit_sha256'], 'Pinned original translation unit')"], 'unit policy')
    need(body.index(files) < body.index(units), 'file/unit order')
    statements(body, ['return manifest'], 'metadata return')
    need(body.index(units) < next(i for i,n in enumerate(body) if isinstance(n, ast.Return)), 'unit/return order')
    return {'file_loop_line': files.lineno, 'replacement_loop_line': repl.lineno, 'unit_loop_line': units.lineno,
            'exact_adaptation_line': f[pos[3]].lineno}

def analyze(data):
    manifest = json.loads(data[MAN])
    files = [x for x in manifest['files'] if x['destination'] == SRC]
    units = [x for x in manifest['native_units'] if x['curated_unit'] == SRC]
    need(len(files) == len(units) == 1, 'manifest uniqueness')
    f, u = files[0], units[0]
    need(f['origin'] == ORIGIN and f['replacements'] == [] and f['sha256'] == SOURCE_HASH and f['origin_sha256'] == SOURCE_HASH, 'file invariant')
    need(u['name'] == 'state-leaf-reads' and u['origin_unit'] == ORIGIN and u['origin_unit_sha256'] == SOURCE_HASH and u['profile'] == 'queue-consumer-a0-a5', 'unit invariant')
    need(digest(data[SRC]) == SOURCE_HASH and data[SRC] == data[ORIGIN], 'source invariant')
    need(data[SRC].count(b'REGION void tsl9_state_leaf_entry_d4ea(void)') == 1, 'D4EA definition')
    return {'policy': policy(data[GUARD]), 'source_sha256': SOURCE_HASH, 'file_record': f, 'unit_record': u}

def hashes(data):
    return {p: digest(v) if isinstance(v, bytes) else v for p, v in data.items()}

def read_errors(data, phase):
    return [phase + '-read: ' + p + ': ' + value
            for p, value in data.items() if not isinstance(value, bytes)]

def main():
    result = {'passed': False, 'model_complete': False, 'evidence': None}
    before = snapshot()
    errors = read_errors(before, 'pre')
    evidence = None
    if not errors:
        try:
            for path, pin in PINS.items():
                need(digest(before[path]) == pin, 'pin mismatch: ' + path)
            evidence = analyze(before)
        except (OSError, ValueError, KeyError, TypeError, SyntaxError) as exc:
            errors.append(str(exc))
    after = snapshot()
    errors.extend(read_errors(after, 'post'))
    identical = not read_errors(before, 'pre') and not read_errors(after, 'post') and before == after
    result['prepost_sha256'] = {'before': hashes(before), 'after': hashes(after), 'identical': identical}
    if not identical and not read_errors(before, 'pre') and not read_errors(after, 'post'):
        errors.append('inputs changed during analysis')
    if errors:
        result['error'] = '; '.join(errors)
    else:
        result['evidence'] = evidence
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
