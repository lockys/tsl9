#!/usr/bin/env python3
import sys
if not sys.flags.isolated:
    sys.stderr.write('requires Python -I\n')
    raise SystemExit(2)
sys.dont_write_bytecode = True
import ast
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GUARD = 'scripts/verify-curated-source.py'
MANIFEST = 'src/source-manifest.json'
ORIGIN = 'experiments/tsl9-control-gates/src/control_gates.v1.c'
DEST = 'src/native/receive/control_gates.c'
CANDIDATE = 'experiments/v4160-81ee-pure-c-candidate-turn73/leaf.c'
PATHS = (GUARD, MANIFEST, ORIGIN, DEST, CANDIDATE, 'src/source-build-manifest.json')

# These are independent structural expectations, not code executed from the target.
EXPECTED = '''
manifest = json.loads(MANIFEST.read_bytes())
for item in manifest['files']:
    origin, dest = ROOT / item['origin'], ROOT / item['destination']
    need(origin.resolve().is_relative_to(ROOT / 'experiments') and dest.resolve().is_relative_to(ROOT / 'src'), 'Bounded source paths')
    need(sha(origin) == item['origin_sha256'] and sha(dest) == item['sha256'], 'Source hash: ' + item['destination'])
    expected = origin.read_text(encoding='utf-8').replace('\\r\\n', '\\n').rstrip() + '\\n'
    for old, new in item['replacements']:
        need(expected.count(old) == 1, 'Unique recorded source adaptation')
        expected = expected.replace(old, new)
    need(dest.read_bytes() == expected.encode('utf-8'), 'Exact recorded adaptations: ' + item['destination'])
'''

def dump(node):
    return ast.dump(node, include_attributes=False)

def structural(tree):
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'metadata']
    if len(functions) != 1:
        return False
    body = functions[0].body
    expected = ast.parse(EXPECTED).body
    # Require unique direct children, preserving order; the complete loop is exact.
    indices = [[i for i, node in enumerate(body) if dump(node) == dump(want)] for want in expected]
    return all(len(x) == 1 for x in indices) and indices[0][0] < indices[1][0]

def main_structural(tree):
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main']
    if len(functions) != 1:
        return False
    # Pin the straight-line parser setup and direct metadata call, not a CFG.
    prefix = ast.parse('''
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--tool-dir', type=Path, help='Local LLVM bin directory; no tools are downloaded.')
p.add_argument('--build-root', type=Path, help='New directory below build/curated-source; defaults to a UUID.')
p.add_argument('--replay', type=Path, help='Read-only verification.json from an existing build.')
a = p.parse_args()
manifest = metadata()
''').body
    body = functions[0].body
    return len(body) >= len(prefix) and all(dump(a) == dump(b) for a, b in zip(body, prefix))

def mutate(tree, kind):
    tree = copy.deepcopy(tree)
    if kind in ('remove_main_metadata', 'conditional_main_metadata', 'late_main_metadata'):
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
        call = fn.body.pop(5)
        if kind == 'conditional_main_metadata':
            fn.body.insert(5, ast.If(test=ast.Constant(value=True), body=[call], orelse=[]))
        elif kind == 'late_main_metadata':
            fn.body.insert(6, call)
        return tree
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'metadata')
    loop = next(n for n in fn.body if isinstance(n, ast.For) and isinstance(n.target, ast.Name) and n.target.id == 'item')
    if kind == 'remove_digest_comparison':
        call = loop.body[2].value
        call.args[0].values.pop()
    elif kind == 'invert_digest_operator':
        loop.body[2].value.args[0].values[0].ops[0] = ast.NotEq()
    elif kind == 'redirect_actual_source':
        loop.body[3].value.left.func.value.func.value.func.value.id = 'dest'
    elif kind == 'remove_exact_adaptation_comparison':
        loop.body.pop()
    else:
        raise ValueError(kind)
    return tree

def snapshot():
    result = {}
    for path in PATHS:
        try:
            raw = (ROOT / path).read_bytes()
            result[path] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
        except OSError as exc:
            result[path] = {'error': type(exc).__name__}
    return result

def main():
    before = snapshot()
    actual = snapshot()
    checks, details, error = {}, {}, None
    try:
        if len(sys.argv) != 1:
            raise ValueError('unexpected arguments')
        data = {p: (ROOT / p).read_bytes() for p in PATHS}
        checks['read_matches_actual'] = all(actual[p].get('sha256') == hashlib.sha256(v).hexdigest() and actual[p].get('bytes') == len(v) for p, v in data.items())
        tree = ast.parse(data[GUARD])
        checks['bounded_metadata_ast'] = structural(tree)
        checks['bounded_main_ast'] = main_structural(tree)
        for kind in ('remove_main_metadata', 'conditional_main_metadata', 'late_main_metadata'):
            changed = mutate(tree, kind)
            checks['mutation_' + kind] = dump(changed) != dump(tree) and not main_structural(changed)
        for kind in ('remove_digest_comparison', 'invert_digest_operator', 'redirect_actual_source', 'remove_exact_adaptation_comparison'):
            changed = mutate(tree, kind)
            checks['mutation_' + kind] = dump(changed) != dump(tree) and not structural(changed)
        manifest = json.loads(data[MANIFEST])
        files = [f for f in manifest['files'] if f['destination'] == DEST]
        units = [u for u in manifest['native_units'] if u['name'] == 'control-gates']
        build = json.loads(data['src/source-build-manifest.json'])
        checks['manifest_mapping'] = len(files) == len(units) == 1 and files[0]['origin'] == ORIGIN and units[0]['origin_unit'] == ORIGIN and units[0]['curated_unit'] == DEST
        checks['manifest_digest_and_adaptations'] = len(files) == 1 and files[0]['replacements'] == [] and files[0]['origin_sha256'] == hashlib.sha256(data[ORIGIN]).hexdigest() and files[0]['sha256'] == hashlib.sha256(data[DEST]).hexdigest()
        checks['source_text_equal'] = data[ORIGIN].decode('utf-8') == data[DEST].decode('utf-8')
        checks['build_selects_formal'] = sum(u.get('name') == 'control-gates' and u.get('curated_unit') == DEST for u in build['native_units']) == 1
        checks['candidate_distinct_text'] = data[CANDIDATE] != data[DEST] and b'unsigned int tsl9_81ee(void)' in data[CANDIDATE]
        details['mapping'] = files
    except Exception as exc:
        error = type(exc).__name__ + ': ' + str(exc)
    finally:
        after = snapshot()
    local = error is None and bool(checks) and all(checks.values()) and before == actual == after
    print(json.dumps({'passed': False, 'local_bounded_checks': local, 'full_guard_semantics_proven': False, 'checks': checks, 'details': details, 'before': before, 'actual': actual, 'after': after, 'unchanged': before == actual == after, 'error': error}, sort_keys=True))
    return 1

if __name__ == '__main__':
    raise SystemExit(main())
