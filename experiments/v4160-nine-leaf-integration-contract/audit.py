#!/usr/bin/env python3
"""Read-only integration preconditions; local receipts are not authorization."""
import ast
import hashlib
import json
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'experiments/v4160-seven-leaf-aggregate/run-normal/tree'
INV = ROOT / 'experiments/v4160-seven-leaf-fresh-rebuild/tree-inventory.json'
PREP = ROOT / 'experiments/v4160-nine-leaf-source-prep/probe.py'
SOURCE = 'src/native/receive/state_leaf_reads.c'
EIGHT = 'src/native/receive/eight_leaf_10408.c'
NINE = 'src/native/receive/nine_leaf_10402.c'
PIN = '6781d1b22060dc2c068e7a0f603b156c2e81769711826361687c255d288cc348'
PREP_PIN = '2f6dea8f65b755ccb6ac4a14bd5aabd47ba414316a7e165be5222dafe4e42c4d'

def require(condition, message):
    if not condition: raise ValueError(message)

def sha(b): return hashlib.sha256(b).hexdigest()

def strict(raw):
    def pairs(items):
        result = {}
        for k, v in items:
            require(k not in result, 'duplicate JSON key: ' + k)
            result[k] = v
        return result
    def invalid(value): raise ValueError('invalid JSON constant: ' + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)

def constants(raw):
    wanted = {'OLD', 'OLD_10408', 'NEW', 'NEIGHBOR', 'BETWEEN', 'LEAF'}
    result = {}
    for node in ast.parse(raw).body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in wanted:
                    require(target.id not in result, 'duplicate constant: ' + target.id)
                    result[target.id] = ast.literal_eval(node.value)
    require(set(result) == wanted and all(type(v) is bytes for v in result.values()), 'prep constants')
    return result

def replace_unique(raw, old, new, label):
    require(bool(old) and raw.count(old) == 1, label + ' old text count')
    return raw.replace(old, new, 1)

def candidate(raw, p):
    eight = replace_unique(raw, p['OLD_10408'], p['NEIGHBOR'], '10408')
    require(eight.count(p['OLD'] + p['BETWEEN'] + p['NEIGHBOR']) == 1, 'leaf adjacency')
    nine = replace_unique(eight, p['OLD'], p['NEW'], '10402')
    require(nine.count(p['NEW'] + p['BETWEEN'] + p['NEIGHBOR']) == 1, 'candidate adjacency')
    return nine

def manifest_guard(manifest, support):
    data = strict(manifest)
    expected = b"if sha(MANIFEST) != '" + sha(manifest).encode() + b"':"
    require(support.count(expected) == 1, 'manifest exact hash guard')
    require(support.count(b"if len(data['native_units']) != 132 or len(data['native_data_units']) != 13:") == 1, 'manifest exact unit guard')
    require(support.count(b'if len(files) != 180 or ') == 1, 'manifest exact files guard')
    require(type(data['files']) is list and len(data['files']) == 180, 'manifest files')
    require(type(data['native_units']) is list and len(data['native_units']) == 132 and len(data['native_data_units']) == 13, 'manifest units')
    for key, seq in [('destination', data['files']), ('name', data['native_units']), ('curated_unit', data['native_units'])]:
        values = [x[key] for x in seq]
        require(len(values) == len(set(values)), 'manifest duplicate ' + key)
    return data

def checked_lstat(path):
    """Check every existing component, including ancestors of missing components."""
    result = None
    for p in (path, *path.parents):
        try:
            s = p.lstat()
        except FileNotFoundError:
            continue
        require(not stat.S_ISLNK(s.st_mode) and not getattr(s, 'st_file_attributes', 0) & 0x400, 'link/reparse: ' + str(p))
        if p == path: result = s
    return result

def snapshot(path):
    s = checked_lstat(path)
    if s is None: raise FileNotFoundError(str(path))
    require(stat.S_ISREG(s.st_mode), 'not file: ' + str(path))
    return path.read_bytes()

def main():
    out = {'passed': False, 'optimize': sys.flags.optimize, 'checks': {}, 'unapproved': ['external approval', 'complete nine-leaf witness and symbol ABI', 'caller relocations', 'live gp', 'manifest and guard delta', 'build flags and mapping']}
    try:
        iraw = snapshot(INV); require(sha(iraw) == PIN, 'inventory pin')
        inv = strict(iraw); require(len(inv) == 440, 'inventory count')
        rawprep = snapshot(PREP); require(sha(rawprep) == PREP_PIN, 'prep pin'); p = constants(rawprep)
        # Restrict comparison to candidate-relevant source, seven existing leaf paths,
        # manifest and ordinary guards; no assumption that the entire trees match.
        paths = [SOURCE] + sorted(x for x in inv if x.startswith('src/native/receive/state_leaf_') and x.endswith('.c') and x != SOURCE) + ['src/source-build-manifest.json', 'scripts/source-build-support.py', 'scripts/verify-curated-source.py', 'scripts/verify-source-aggregate.py']
        observations = {}
        for path in paths:
            before = snapshot(BASE / path); require(sha(before) == inv[path], 'baseline pin: ' + path)
            try: current = snapshot(ROOT / path)
            except FileNotFoundError: current = None
            observations[path] = {'baseline_sha256': sha(before), 'current_sha256': sha(current) if current is not None else None, 'equal': current == before}
        base = snapshot(BASE / SOURCE); proposed = candidate(base, p)
        out['checks']['candidate_source'] = {'changed': proposed != base, 'sha256': sha(proposed), 'only_two_exact_replacements': True}
        out['checks']['formal_vs_seven_baseline'] = observations
        out['checks']['new_leaf_paths_absent'] = {x: checked_lstat(ROOT / x) is None for x in (EIGHT, NINE)}
        manifest = snapshot(BASE / 'src/source-build-manifest.json'); support = snapshot(BASE / 'scripts/source-build-support.py')
        m = manifest_guard(manifest, support)
        out['checks']['baseline_manifest_guards'] = {'sha256': sha(manifest), 'files': len(m['files']), 'native_units': len(m['native_units']), 'native_data_units': len(m['native_data_units'])}
        out['required_delta'] = [SOURCE + ': replace two exact definitions by declarations', EIGHT + ': add reviewed leaf', NINE + ': add reviewed leaf', 'src/source-build-manifest.json: update file hashes/inventory and two units', 'guard references, counts, build flags and placement: identify and independently review exact changes']
        out['reason'] = 'FAIL-CLOSED: snapshots and local pins cannot approve integration'
    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as exc:
        out['reason'] = str(exc)
    print(json.dumps(out, indent=2))
    return 1

if __name__ == '__main__': sys.exit(main())
