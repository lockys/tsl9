#!/usr/bin/env python3
"""Static local correspondence only; no approval or build execution."""
import ast
import hashlib
import json
import ntpath
import re
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'experiments/v4160-seven-leaf-aggregate/run-normal/tree'
EIGHT = ROOT / 'experiments/v4160-eight-leaf-aggregate/run-work-01/tree'
INV = ROOT / 'experiments/v4160-seven-leaf-fresh-rebuild/tree-inventory.json'
PREP = ROOT / 'experiments/v4160-nine-leaf-source-prep/probe.py'
DELTA = ROOT / 'experiments/v4160-nine-leaf-tree-delta-proof/audit.py'
ATTEMPT = ROOT / 'experiments/v4160-nine-leaf-build-attempt/probe.py'
RECEIPTS = ['experiments/v4160-nine-leaf-build-attempt/run-normal-03/argv.jsonl', 'experiments/v4160-nine-leaf-build-attempt/run-O-02/argv.jsonl']

def fail(message):
    raise ValueError(message)
def sha(raw):
    return hashlib.sha256(raw).hexdigest()
def pin(raw, digest, label):
    if sha(raw) != digest: fail('pin mismatch: ' + label)
def strict(raw):
    def pairs(items):
        out = {}
        for k, v in items:
            if k in out: fail('duplicate JSON key: ' + k)
            out[k] = v
        return out
    def invalid(x): fail('invalid JSON constant: ' + x)
    return json.loads(raw.decode('utf-8'), object_pairs_hook=pairs, parse_constant=invalid)
def safe(path):
    if not isinstance(path, str) or not path.startswith('src/') or any(not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*', x) or x.endswith('.') or re.fullmatch(r'(?i:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?', x) for x in path.split('/')):
        fail('unsafe source path: ' + str(path))
def windows_root(root):
    # Accept only canonical drive-absolute backslash paths with conservative ASCII segments.
    if not re.fullmatch(r'[A-Z]:\\[^/]*', root) or not ntpath.isabs(root) or ntpath.normpath(root) != root:
        fail('invalid Windows root')
    parts = root[3:].split('\\')
    for part in parts:
        if (not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_. -]*', part)
                or part.endswith(('.', ' '))
                or re.fullmatch(r'(?i:con|prn|aux|nul|com[1-9]|lpt[1-9]) *(?:\..*)?', part)):
            fail('invalid Windows root')

def snapshot(root):
    files = {}
    for p in (root, *root.parents):
        s = p.lstat()
        if stat.S_ISLNK(s.st_mode) or getattr(s, 'st_file_attributes', 0) & 0x400: fail('symlink/reparse ancestor')
    def walk(p):
        s = p.lstat()
        if stat.S_ISLNK(s.st_mode) or getattr(s, 'st_file_attributes', 0) & 0x400: fail('symlink/reparse tree')
        if stat.S_ISDIR(s.st_mode):
            for q in sorted(p.iterdir()): walk(q)
        elif stat.S_ISREG(s.st_mode): files[p.relative_to(root).as_posix()] = p.read_bytes()
        else: fail('special tree entry')
    walk(root)
    return files

def constants(raw, wanted):
    result = {}
    for node in ast.parse(raw).body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in wanted:
                    if target.id in result: fail('duplicate constant: ' + target.id)
                    result[target.id] = ast.literal_eval(node.value)
    if set(result) != set(wanted): fail('missing constants')
    return result

def expected(tree, inventory_raw, eight_raw, prep_raw, delta_raw, attempt_raw):
    pin(inventory_raw, '6781d1b22060dc2c068e7a0f603b156c2e81769711826361687c255d288cc348', 'inventory')
    inv = strict(inventory_raw)
    if len(inv) != 440 or set(tree) != set(inv): fail('baseline tree paths')
    for p in inv:
        if sha(tree[p]) != inv[p]: fail('baseline tree bytes: ' + p)
    pin(eight_raw, 'f3414bb6b71720b9a3ef1eacd93744d5a6eeda304cd7b5a05cf36cb80894203f', 'eight manifest')
    pin(prep_raw, '2f6dea8f65b755ccb6ac4a14bd5aabd47ba414316a7e165be5222dafe4e42c4d', 'prep')
    pin(attempt_raw, 'c25bf85805d0cd03edf665a6905b937ae71bb5854eb57bc3f9ef7e5fe3c86d1c', 'nine declaration')
    aggregate = ast.parse(tree['scripts/verify-source-aggregate.py'])
    assignments = {n.targets[0].id: n.value for n in aggregate.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
    for key in ('window', 'opaque'):
        node = assignments.get(key)
        if not isinstance(node, ast.IfExp) or ast.dump(node.test) != ast.dump(ast.parse('a.compact_map', mode='eval').body) or ast.dump(node.body) != ast.dump(ast.parse("manifest['" + key + "']", mode='eval').body): fail('aggregate manifest selection: ' + key)
    if not any(isinstance(n, ast.Constant) and n.value == '--compact-map' for n in ast.walk(ast.parse(attempt_raw))): fail('compact map declaration')
    seven = strict(tree['src/source-build-manifest.json']); eight = strict(eight_raw)
    for k in ('native_data_units', 'window', 'opaque'):
        if eight[k] != seven[k]: fail('manifest continuity: ' + k)
    if eight['native_units'][:-1] != seven['native_units']: fail('manifest continuity: native_units')
    leaf8 = {'curated_unit':'src/native/receive/eight_leaf_10408.c','name':'state-leaf-10408','profile':'queue-consumer-a0-a5'}
    if eight['native_units'][-1] != leaf8: fail('eight leaf identity')
    prep = constants(prep_raw, {'SOURCE','LEAF_PATH','OLD','OLD_10408','NEW','NEIGHBOR','BETWEEN','LEAF'})
    delta = constants(delta_raw, {'LEAF8','LEAF8_BYTES'})
    if delta['LEAF8'] != leaf8['curated_unit'] or sha(delta['LEAF8_BYTES']) != '5ab82f376fca7c16e1226b16c277f1780d291ca2fbe53bcba9d2735376c5ef92': fail('eight leaf bytes')
    # Check the historical nine declaration as syntax, never execute its build code.
    pattern = "m['native_units'].append({'curated_unit': prep.LEAF_PATH, 'name': 'state-leaf-10402', 'profile': units[0]['profile']})"
    needle = ast.dump(ast.parse(pattern).body[0], include_attributes=False)
    if sum(ast.dump(n, include_attributes=False) == needle for n in ast.walk(ast.parse(attempt_raw))) != 1: fail('nine AST declaration')
    source = prep['SOURCE']; safe(source); safe(prep['LEAF_PATH'])
    parent_record(seven, source)
    raw = tree[source]
    if raw.count(prep['OLD_10408']) != 1: fail('eight source transform')
    eight_source = raw.replace(prep['OLD_10408'], prep['NEIGHBOR'], 1)
    if eight_source.count(prep['OLD'] + prep['BETWEEN'] + prep['NEIGHBOR']) != 1: fail('nine source transform')
    candidate = dict(tree)
    candidate[source] = eight_source.replace(prep['OLD'], prep['NEW'], 1)
    for p, b in ((delta['LEAF8'], delta['LEAF8_BYTES']), (prep['LEAF_PATH'], prep['LEAF'])):
        safe(p)
        if p in candidate: fail('leaf already exists')
        candidate[p] = b
    units = seven['native_units'] + seven['native_data_units'] + [seven['window'], seven['opaque'], leaf8, {'name':'state-leaf-10402','curated_unit':prep['LEAF_PATH']}]
    if len(units) != 149: fail('unit count')
    names, paths = set(), set()
    for u in units:
        name, path = u['name'], u['curated_unit']; safe(path)
        if not isinstance(name, str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]*', name): fail('unsafe unit name')
        if name in names: fail('duplicate unit name: ' + name)
        if path.lower() in paths: fail('duplicate unit path: ' + path)
        if path not in candidate: fail('missing source: ' + path)
        names.add(name); paths.add(path.lower())
    return {u['name']:u['curated_unit'] for u in units}

def parent_record(manifest, source):
    parents = [u for u in manifest['native_units'] if u['curated_unit'] == source]
    if len(parents) != 1: fail('state-leaf parent not unique')
    return parents[0]

def analyze(raw, mapping):
    if not raw.endswith(b'\n'): fail('missing final LF')
    records = [strict(line) for line in raw.splitlines()]
    if len(records) != 306: fail('record count')
    seen, sources, rows = set(), set(), []
    root = None
    for n, a in enumerate(records[:298], 1):
        if not isinstance(a, list) or any(not isinstance(x, str) or not x or '\0' in x for x in a): fail('invalid argv')
        if a.count('-x') != 1 or a.index('-x') + 1 >= len(a) or a.count('-c') != 1 or a.count('-o') != 1 or a.index('-o') != len(a)-2: fail('invalid compile structure')
        m = re.fullmatch(r'(.*)\\build\\(c|cpp)\\([a-z0-9-]+)\\unit\.o', a[-1])
        if not m: fail('invalid output path')
        r, mode, name = m.groups()
        try: windows_root(r)
        except ValueError as exc: fail(f'line {n}: {exc}')
        if not re.fullmatch(r'v4160-nine-leaf-[A-Za-z0-9_-]+', r.split('\\')[-1]): fail('invalid output path')
        if root is None: root = r
        if r != root: fail(f'line {n}: root mismatch')
        if (a[a.index('-x')+1], mode) not in (('c','c'), ('c++','cpp')): fail('language mismatch')
        if (mode, name) in seen: fail('duplicate unit')
        seen.add((mode, name))
        if name not in mapping: fail('unknown unit: ' + name)
        suffix = '\\tree\\' + mapping[name].replace('/', '\\')
        if not a[-3].endswith(suffix): fail(f'line {n}: source mismatch: ' + name)
        source_root = a[-3][:-len(suffix)]
        try: windows_root(source_root)
        except ValueError as exc: fail(f'line {n}: {exc}')
        if source_root != root: fail(f'line {n}: source mismatch: ' + name)
        if (mode, a[-3].lower()) in sources: fail('duplicate source')
        sources.add((mode, a[-3].lower()))
        rows.append({'line':n, 'mode':mode, 'name':name, 'source':mapping[name], 'resolved':True})
    if len(seen) != 298: fail('missing unit')
    return rows

def main():
    result = {'passed':False, 'optimize':sys.flags.optimize, 'approval':False, 'runs':{}, 'unresolved':['build flags','tool identity','provenance','link and object correspondence']}
    try:
        tree = snapshot(BASE)
        # Manifest is separately snapshotted, not taken from an argv receipt.
        eight_tree = snapshot(EIGHT)
        prep_raw = PREP.read_bytes()
        mapping = expected(tree, INV.read_bytes(), eight_tree['src/source-build-manifest.json'], prep_raw, DELTA.read_bytes(), ATTEMPT.read_bytes())
        result['mapping'] = mapping
        parent = parent_record(strict(tree['src/source-build-manifest.json']), constants(prep_raw, {'SOURCE'})['SOURCE'])
        result['state_leaf_10402_profile'] = {'parent': parent, 'inherited_profile': parent['profile'], 'flags_verified': False}
        for path in RECEIPTS: result['runs'][path] = analyze((ROOT/path).read_bytes(), mapping)
    except (ValueError, OSError, KeyError, TypeError, SyntaxError, UnicodeError) as exc:
        result['error'] = str(exc)
        # Do not retain partially validated rows after a global policy failure.
        result['runs'] = {p: [{'line': n, 'resolved': False} for n in range(1, 299)] for p in RECEIPTS}
    print(json.dumps(result, indent=2)); return 1
if __name__ == '__main__': sys.exit(main())
