#!/usr/bin/env python3
"""Bounded offline data argv investigation; never build authorization."""
import ast
import hashlib
import json
import ntpath
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
EIGHT = ROOT / 'experiments/v4160-eight-leaf-aggregate/run-work-01/tree'
PINS = {
    EIGHT / 'src/source-build-manifest.json': 'f3414bb6b71720b9a3ef1eacd93744d5a6eeda304cd7b5a05cf36cb80894203f',
    EIGHT / 'scripts/source-build-support.py': '9442f18c7072f1ba9ebfbf409d8051d0678e56ea60af71fa112b268bf55f574d',
    EIGHT / 'scripts/verify-source-aggregate.py': '0c087b410c1530e2f1080d0621e0904d297948b917f4e12add4230e70cdde070',
}
TRACES = {
    ROOT / 'experiments/v4160-nine-leaf-build-attempt/run-normal-03/argv.jsonl': '8b1fbacd6e6f132d8d2f7be6f3b298df9c30d264fdcb3d2bdeae5eb43f81a1f5',
    ROOT / 'experiments/v4160-nine-leaf-build-attempt/run-O-02/argv.jsonl': '21013195622d69b6e797fa2f62ffafecc9fb21d43a39354ebd32f9016720d4b3',
}
# Local reconstruction of the pinned probe's TOOLS expression; host home is
# not historical authorization and the executable bytes are not verified.
CLANG = ntpath.join(ntpath.normpath(str(Path.home())), 'AppData', 'Local', 'Android', 'Sdk', 'ndk', '27.1.12297006', 'toolchains', 'llvm', 'prebuilt', 'windows-x86_64', 'bin', 'clang.exe')

def pin(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError('pin mismatch: ' + str(path))
    return raw

def strict(raw):
    def pairs(items):
        result = {}
        for k, v in items:
            if k in result:
                raise ValueError('duplicate JSON key: ' + k)
            result[k] = v
        return result
    def invalid(value):
        raise ValueError('invalid JSON constant: ' + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)

def shape(node):
    return ast.dump(node, include_attributes=False)

def statements(text):
    return [shape(n) for n in ast.parse(text).body]

def derive(manifest_raw, support_raw, aggregate_raw):
    manifest = strict(manifest_raw)
    support = ast.parse(support_raw)
    aggregate = ast.parse(aggregate_raw)
    def function(tree, name):
        found = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name]
        if len(found) != 1:
            raise ValueError('function count: ' + name)
        return found[0]
    expected_data = ast.parse('''def data_flags(unit, mode):
    if _manifest is None:
        raise ValueError('Source metadata must be checked first')
    return _manifest['data_profiles'][unit['profile']][mode]
''').body[0]
    if shape(function(support, 'data_flags')) != shape(expected_data):
        raise ValueError('data_flags AST guard')
    fn = function(aggregate, 'compile_one')
    expected_fn = ast.parse('''def compile_one(job):
    unit, mode, kind = job
    folder = out / mode / unit['name']
    if kind == 'code':
        cmd = module['command']({'clang': tools['clang']}, unit, mode, 'curated', folder)
    else:
        flags = module['data_flags'](unit, mode) if a.compact_map else json.loads((ROOT / unit['spec']).read_text(encoding='utf-8'))['flags'][mode]
        cmd = [tools['clang'], *flags, '-c', '-MD', '-MF', folder / 'unit.d', '-MT', 'unit.o', ROOT / unit['curated_unit'], '-o', folder / 'unit.o']
    run(cmd)
    module['dependencies'](folder, 'curated', resource)
    return (unit['name'], mode), folder / 'unit.o'
''').body[0]
    if shape(fn) != shape(expected_fn):
        raise ValueError('compile_one AST guard')
    wanted = statements("""data = manifest['native_data_units']
window = manifest['window'] if a.compact_map else None
opaque = manifest['opaque'] if a.compact_map else None
jobs += [(u, mode, 'data') for u in data + [window, opaque] for mode in ('c', 'cpp')]
""")
    # Check the complete data scheduling expression and compact arms. Legacy
    # noncompact arms are intentionally outside this bounded investigation.
    def assignment(name):
        nodes = [n for n in aggregate.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id == name]
        if len(nodes) != 1:
            raise ValueError('assignment count: ' + name)
        return nodes[0]
    if shape(assignment('data')) != wanted[0]:
        raise ValueError('data source AST guard')
    for name in ('window', 'opaque'):
        value = assignment(name).value
        if not isinstance(value, ast.IfExp) or shape(value.test) != shape(ast.parse('a.compact_map', mode='eval').body) or shape(value.body) != shape(ast.parse("manifest['%s']" % name, mode='eval').body):
            raise ValueError(name + ' compact AST guard')
    aug = [n for n in aggregate.body if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name) and n.target.id == 'jobs']
    if len(aug) != 1 or shape(aug[0]) != wanted[3]:
        raise ValueError('jobs AST guard')
    units = manifest['native_data_units'] + [manifest['window'], manifest['opaque']]
    if len(units) != 15 or len({u['name'] for u in units}) != 15 or len({u['curated_unit'] for u in units}) != 15:
        raise ValueError('data unit inventory guard')
    expected = {}
    for u in units:
        for mode in ('c', 'cpp'):
            flags = manifest['data_profiles'][u['profile']][mode]
            if not isinstance(flags, list) or not all(isinstance(x, str) for x in flags):
                raise ValueError('profile guard')
            expected[mode, u['name']] = (u['curated_unit'], u['profile'], flags)
    return expected

def compare(raw, expected, known_names):
    if not raw.endswith(b'\n'):
        raise ValueError('missing final LF')
    rows = [strict(line) for line in raw.splitlines()]
    errors, comparisons, seen = [], [], set()
    if len(rows) != 306:
        errors.append('record count')
    pattern = re.compile(r'^([A-Za-z]:\\(?:[^\\/:]+\\)*v4160-nine-leaf-[A-Za-z0-9_-]+)\\build\\(c|cpp)\\([^\\/:]+)\\unit\.o$')
    roots = set()
    for i, row in enumerate(rows[:298], 1):
        if not isinstance(row, list) or not all(isinstance(x, str) for x in row) or row.count('-o') != 1 or row.index('-o') != len(row)-2:
            errors.append('line %d output guard' % i); continue
        match = pattern.fullmatch(row[-1])
        if not match or ntpath.normpath(match.group(1)) != match.group(1):
            errors.append('line %d output path guard' % i); continue
        root, mode, name = match.groups()
        roots.add(root)
        key = (mode, name)
        if name not in known_names:
            errors.append('line %d unknown unit %s' % (i, name))
        if key not in expected:
            continue
        if key in seen:
            errors.append('line %d duplicate %s/%s' % (i, mode, name))
        seen.add(key)
        source, profile, flags = expected[key]
        folder = ntpath.join(root, 'build', mode, name)
        wanted = [CLANG] + flags + ['-c', '-MD', '-MF', ntpath.join(folder, 'unit.d'), '-MT', 'unit.o', ntpath.join(root, 'tree', source.replace('/', '\\')), '-o', ntpath.join(folder, 'unit.o')]
        guards = [{'index': n, 'expected': wanted[n] if n < len(wanted) else None, 'actual': row[n] if n < len(row) else None} for n in range(max(len(wanted), len(row))) if n >= len(wanted) or n >= len(row) or wanted[n] != row[n]]
        comparisons.append({'line': i, 'mode': mode, 'unit': name, 'profile': profile, 'match': not guards, 'guards': guards, 'expected': wanted, 'actual': row})
    if len(roots) != 1:
        errors.append('receipt root consistency guard')
    missing = sorted('%s/%s' % key for key in set(expected) - seen)
    if missing:
        errors.append('missing data keys')
    return {'comparisons': comparisons, 'count': len(comparisons), 'missing': missing, 'errors': errors, 'literal_roots_post_observed': sorted(roots), 'bounded_match': len(comparisons) == 30 and not errors and all(c['match'] for c in comparisons)}

def main():
    result = {'passed': False, 'status': 'INCOMPLETE', 'runs': {}, 'unresolved': ['nine-leaf patch and scheduling not independently proven; bounded comparisons are not authorization', 'other compile commands and records 299-306', 'compiler binary identity, execution and trace completeness', 'historical provenance and file contents']}
    try:
        snapshot = {p: pin(p, h) for p, h in PINS.items()}
        expected = derive(*(snapshot[p] for p in PINS))
        manifest = strict(snapshot[EIGHT / 'src/source-build-manifest.json'])
        # The ninth name is a provisional discriminator, not patch proof.
        known = {u['name'] for u in manifest['native_units']} | {name for _, name in expected} | {'state-leaf-10402'}
        for p, h in TRACES.items():
            result['runs'][str(p.relative_to(ROOT))] = compare(pin(p, h), expected, known)
    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as exc:
        result['error'] = str(exc)
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
