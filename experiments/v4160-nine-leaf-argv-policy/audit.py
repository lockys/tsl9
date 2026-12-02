#!/usr/bin/env python3
"""Partial offline path reconciliation; never an argv approval."""
import hashlib
import json
import ntpath
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'experiments/v4160-seven-leaf-aggregate/run-normal/tree'
EIGHT = ROOT / 'experiments/v4160-eight-leaf-aggregate/run-work-01/tree'
PINFILE = ROOT / 'experiments/v4160-seven-leaf-fresh-rebuild/tree-inventory.json'
PINS = {
    'experiments/v4160-nine-leaf-build-attempt/run-normal-03/argv.jsonl': '8b1fbacd6e6f132d8d2f7be6f3b298df9c30d264fdcb3d2bdeae5eb43f81a1f5',
    'experiments/v4160-nine-leaf-build-attempt/run-O-02/argv.jsonl': '21013195622d69b6e797fa2f62ffafecc9fb21d43a39354ebd32f9016720d4b3',
}

def sha(b):
    return hashlib.sha256(b).hexdigest()

def strict(raw):
    def pairs(items):
        d = {}
        for k, v in items:
            if k in d:
                raise ValueError('duplicate key: ' + k)
            d[k] = v
        return d
    def invalid(x):
        raise ValueError('invalid constant: ' + x)
    return json.loads(raw.decode('utf-8'), object_pairs_hook=pairs, parse_constant=invalid)

def read_pin(path, pin):
    raw = path.read_bytes()
    if sha(raw) != pin:
        raise ValueError('pin mismatch: ' + str(path))
    return raw

def expected():
    inventory = strict(read_pin(PINFILE, '6781d1b22060dc2c068e7a0f603b156c2e81769711826361687c255d288cc348'))
    def baseline(name):
        return read_pin(BASE / name, inventory[name])
    seven = strict(baseline('src/source-build-manifest.json'))
    baseline('scripts/verify-source-aggregate.py')
    eight = strict(read_pin(EIGHT / 'src/source-build-manifest.json', 'f3414bb6b71720b9a3ef1eacd93744d5a6eeda304cd7b5a05cf36cb80894203f'))
    read_pin(EIGHT / 'scripts/verify-source-aggregate.py', '0c087b410c1530e2f1080d0621e0904d297948b917f4e12add4230e70cdde070')
    read_pin(ROOT / 'experiments/v4160-nine-leaf-build-attempt/probe.py', 'c25bf85805d0cd03edf665a6905b937ae71bb5854eb57bc3f9ef7e5fe3c86d1c')
    if eight['native_units'][:-1] != seven['native_units'] or eight['native_data_units'] != seven['native_data_units']:
        raise ValueError('seven to eight units mismatch')
    leaf8 = {'curated_unit': 'src/native/receive/eight_leaf_10408.c', 'name': 'state-leaf-10408', 'profile': 'queue-consumer-a0-a5'}
    if eight['native_units'][-1] != leaf8:
        raise ValueError('eight leaf mismatch')
    leaf9 = {'name': 'state-leaf-10402', 'curated_unit': 'src/native/receive/nine_leaf_10402.c'}
    # Verify the path against the separately pinned source-preparation script, not argv.
    prep = read_pin(ROOT / 'experiments/v4160-nine-leaf-source-prep/probe.py', '2f6dea8f65b755ccb6ac4a14bd5aabd47ba414316a7e165be5222dafe4e42c4d')
    if leaf9['curated_unit'].encode() not in prep:
        raise ValueError('nine leaf path not literal in prep; manual derivation required')
    units = eight['native_units'] + eight['native_data_units'] + [eight['window'], eight['opaque'], leaf9]
    if len(units) != 149 or len({u['name'] for u in units}) != 149 or len({u['curated_unit'] for u in units}) != 149:
        raise ValueError('expected mapping is not bijective')
    return {u['name']: 'tree/' + u['curated_unit'] for u in units}

def analyze(raw, mapping):
    if not raw.endswith(b'\n'):
        raise ValueError('missing final LF')
    records = [strict(line) for line in raw.splitlines()]
    if len(records) != 306:
        raise ValueError('record count')
    rows, errors, seen = [], [], set()
    missing_observations = {'source': [], 'output': []}
    sources, outputs = set(), set()
    receipt_root = None
    def path_key(path):
        return ntpath.normcase(ntpath.normpath(path))
    def inside_root(path):
        try:
            return ntpath.isabs(path) and path_key(ntpath.commonpath([receipt_root, path])) == path_key(receipt_root)
        except ValueError:
            return False
    for n, a in enumerate(records[:298], 1):
        if not isinstance(a, list) or any(not isinstance(x, str) for x in a):
            raise ValueError('invalid record: ' + str(n))
        if a.count('-x') != 1 or a.index('-x') + 1 >= len(a):
            raise ValueError('invalid -x: ' + str(n))
        if a.count('-c') != 1:
            raise ValueError('invalid -c: ' + str(n))
        if a.count('-o') != 1 or a.index('-o') != len(a) - 2:
            raise ValueError('invalid -o: ' + str(n))
        lang = a[a.index('-x') + 1]
        match = re.fullmatch(r'([A-Za-z]:\\[^/]*?\\v4160-nine-leaf-[A-Za-z0-9_-]+)\\build\\(c|cpp)\\([^\\]+)\\unit\.o', a[-1])
        if not match:
            raise ValueError('invalid output: ' + str(n))
        row_root, mode, name = match.groups()
        if receipt_root is None:
            # This is only a lexical anchor from untrusted evidence, not authorization.
            receipt_root = ntpath.normpath(row_root)
        elif path_key(row_root) != path_key(receipt_root):
            errors.append({'line': n, 'error': 'output root mismatch', 'actual': row_root, 'expected': receipt_root})
        source = ntpath.join(receipt_root, mapping.get(name, 'UNKNOWN').replace('/', '\\'))
        if (lang, mode) not in [('c', 'c'), ('c++', 'cpp')]:
            errors.append({'line': n, 'error': 'language'})
        if name not in mapping:
            errors.append({'line': n, 'error': 'unknown unit', 'unit': name})
        elif path_key(a[-3]) != path_key(source):
            errors.append({'line': n, 'error': 'source mismatch', 'unit': name, 'actual': a[-3], 'expected': source})
        for kind, path in (('source', a[-3]), ('output', a[-1])):
            if not inside_root(path):
                errors.append({'line': n, 'error': kind + ' outside receipt root', 'actual': path})
        if (mode, name) in seen:
            errors.append({'line': n, 'error': 'duplicate unit', 'unit': name})
        seen.add((mode, name))
        source_key = (mode, path_key(a[-3]))
        output_key = path_key(a[-1])
        if source_key in sources:
            errors.append({'line': n, 'error': 'duplicate source'})
        if output_key in outputs:
            errors.append({'line': n, 'error': 'duplicate output'})
        sources.add(source_key)
        outputs.add(output_key)
        for arg in a[1:]:
            if ntpath.isabs(arg):
                if not inside_root(arg):
                    errors.append({'line': n, 'error': 'absolute path outside root', 'actual': arg})
        for kind, p in (('source', a[-3]), ('output', a[-1])):
            if not Path(p).is_file():
                missing_observations[kind].append({'line': n, 'path': p})
        rows.append({'line': n, 'language': lang, 'unit': name, 'source': a[-3], 'output': a[-1]})
    missing = sorted([mode + '/' + name for mode in ('c', 'cpp') for name in mapping if (mode, name) not in seen])
    missing_files = {}
    for kind, observations in missing_observations.items():
        distinct = sorted({path_key(item['path']) for item in observations})
        missing_files[kind] = {'observation_count': len(observations), 'observations': observations,
                               'distinct_path_count': len(distinct), 'distinct_normalized_paths': distinct}
    return {'receipt_root': receipt_root, 'receipt_root_basis': 'lexically derived from first output; not externally authorized or proven',
            'rows': rows, 'path_errors': errors, 'missing_units': missing, 'files_not_present_on_this_host': missing_files,
            'unresolved_records': list(range(299, 307)),
            'unresolved_policy': ['all compiler flags and tool identity']}

def report(records):
    """Build the incomplete report from in-memory JSONL bytes keyed by run path."""
    result = {'passed': False, 'status': 'INCOMPLETE', 'unresolved': ['all compiler flags and tool identity', 'link/objcopy records and association', 'historical file contents and provenance', 'mutation matrix', 'full eight tree declaration verification'], 'runs': {}}
    try:
        mapping = expected()
        result['expected'] = mapping
        result['derivation'] = '133 eight code + 13 data + window + opaque + nine leaf = 149 per language; seven code 132'
        for path, raw in records.items():
            result['runs'][path] = analyze(raw, mapping)
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        result['error'] = str(exc)
    return result

def main():
    try:
        records = {path: read_pin(ROOT / path, pin) for path, pin in PINS.items()}
    except (OSError, ValueError) as exc:
        result = {'passed': False, 'status': 'INCOMPLETE', 'unresolved': ['all compiler flags and tool identity', 'link/objcopy records and association', 'historical file contents and provenance', 'mutation matrix', 'full eight tree declaration verification'], 'runs': {}, 'error': str(exc)}
    else:
        result = report(records)
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
