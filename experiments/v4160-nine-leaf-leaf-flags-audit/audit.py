#!/usr/bin/env python3
"""Read-only leaf argv investigation; neither a build nor an approval."""
import ast
import copy
import builtins
import hashlib
import json
import ntpath
import re
import types
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
HELPERS = (
    ('experiments/v4160-nine-leaf-argv-flags-audit/audit.py', '28e287376067ab8adbed4cf55d5776f07d7c3c2903473b8f3934c6fcf694933e'),
    ('experiments/v4160-nine-leaf-argv-policy/audit.py', '870e08b716643cb5402ebe9fd6337be9175d81bc42ae9fe9b10003dee5a2b7b5'),
)


def load_helpers(root=ROOT):
    # Verify the complete closure before executing either helper, and execute the
    # verified buffers, not a second filesystem read or a bytecode cache.
    buffers = []
    for name, pin in HELPERS:
        raw = (root / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != pin:
            raise ValueError('helper pin mismatch: ' + name)
        buffers.append(raw)
    policy = types.ModuleType('previous_policy')
    policy.__file__ = str(root / HELPERS[1][0])
    exec(compile(buffers[1], policy.__file__, 'exec'), policy.__dict__)

    # The pinned flags helper's loader is redirected to the already verified
    # policy; it must never reopen the nested path through importlib.
    loader = types.SimpleNamespace(exec_module=lambda module: None)
    util = types.SimpleNamespace(spec_from_file_location=lambda name, path: types.SimpleNamespace(loader=loader),
                                 module_from_spec=lambda spec: policy)
    real_import = builtins.__import__
    def injected_import(name, *args, **kwargs):
        if name == 'importlib.util':
            return types.SimpleNamespace(util=util)
        return real_import(name, *args, **kwargs)
    flags = types.ModuleType('prior_flags')
    flags.__file__ = str(root / HELPERS[0][0])
    flags.__dict__['__builtins__'] = dict(vars(builtins), __import__=injected_import)
    exec(compile(buffers[0], flags.__file__, 'exec'), flags.__dict__)
    return flags, policy


prior, old = load_helpers()


def same(a, b):
    return ast.dump(a, include_attributes=False) == ast.dump(b, include_attributes=False)


def proposal(support):
    """Extract the conditional replacement from the pinned disabled attempt, not execute it.

    The separate computed manifest-digest replacement is deliberately unresolved.
    """
    probe = old.read_pin(ROOT / 'experiments/v4160-nine-leaf-build-attempt/probe.py', 'c25bf85805d0cd03edf665a6905b937ae71bb5854eb57bc3f9ef7e5fe3c86d1c')
    prep = old.read_pin(ROOT / 'experiments/v4160-nine-leaf-source-prep/probe.py', '2f6dea8f65b755ccb6ac4a14bd5aabd47ba414316a7e165be5222dafe4e42c4d')
    prep_tree = ast.parse(prep)
    literals = {n.targets[0].id: ast.literal_eval(n.value) for n in prep_tree.body
                if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
                and n.targets[0].id in ('SOURCE', 'LEAF_PATH')}
    pt = ast.parse(probe)
    loops = [n for n in ast.walk(pt) if isinstance(n, ast.For) and isinstance(n.iter, ast.Tuple)
             and any(isinstance(x, ast.Call) and isinstance(x.func, ast.Name) and x.func.id == 'once' for x in ast.walk(n))
             and len(n.iter.elts) == 4]
    if len(loops) != 1:
        raise ValueError('support replacement loop not unique')
    pairs = loops[0].iter.elts
    # Reject changes to the complete known structure, including the nonliteral digest pair.
    if not same(pairs[0], ast.parse('(sha(old_manifest), sha(new_manifest))', mode='eval').body):
        raise ValueError('unsupported manifest digest replacement')
    for node, expected in zip(pairs[1:3], [('len(files) != 181', 'len(files) != 182'), ("len(data['native_units']) != 133", "len(data['native_units']) != 134")]):
        if ast.literal_eval(node) != expected:
            raise ValueError('unexpected inventory replacement')
    eight_leaf = 'src/native/receive/eight_leaf_10408.c'
    def literal_expr(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, str): return n.value
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add): return literal_expr(n.left) + literal_expr(n.right)
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
            if (n.value.id, n.attr) == ('audit', 'LEAF'): return eight_leaf
            if (n.value.id, n.attr) == ('prep', 'LEAF_PATH'): return literals['LEAF_PATH']
        raise ValueError('nonliteral conditional replacement')
    if not isinstance(pairs[3], ast.Tuple) or len(pairs[3].elts) != 2:
        raise ValueError('invalid conditional replacement')
    before, after = (literal_expr(n).encode() for n in pairs[3].elts)
    if support.count(before) != 1:
        raise ValueError('conditional old bytes not unique')
    changed = support.replace(before, after, 1)
    a, b = ast.parse(support), ast.parse(changed)
    def command(t):
        return next(n for n in t.body if isinstance(n, ast.FunctionDef) and n.name == 'command')
    ca, cb = command(a), command(b)
    ra = next(n.value for n in ca.body if isinstance(n, ast.Return))
    rb = next(n.value for n in cb.body if isinstance(n, ast.Return))
    expected = copy.deepcopy(a)
    re = next(n.value for n in command(expected).body if isinstance(n, ast.Return))
    gp = re.elts[2].value.orelse
    if not isinstance(gp, ast.IfExp) or not isinstance(gp.test.comparators[0], ast.Tuple):
        raise ValueError('unexpected GP condition')
    gp.test.comparators[0].elts.append(ast.Constant(literals['LEAF_PATH']))
    if not same(expected, b) or not same(ra.elts[0], rb.elts[0]):
        raise ValueError('conditional AST diff not exactly ninth GP member')
    return b, literals


def derive():
    support = old.read_pin(old.EIGHT / 'scripts/source-build-support.py', prior.EIGHT_SUPPORT_PIN)
    # This also verifies the exact command tail, folder and source expressions.
    prior.ordinary_expected(support)
    tree, literals = proposal(support)
    manifest = old.strict(old.read_pin(old.EIGHT / 'src/source-build-manifest.json', 'f3414bb6b71720b9a3ef1eacd93744d5a6eeda304cd7b5a05cf36cb80894203f'))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'command')
    ret = next(n.value for n in fn.body if isinstance(n, ast.Return))
    condition = ret.elts[2].value
    def group(node, flags):
        if not isinstance(node, ast.IfExp) or not same(node.test.left, ast.parse("unit['curated_unit']", mode='eval').body) or len(node.test.ops) != 1 or not isinstance(node.test.ops[0], ast.In):
            raise ValueError('unsupported conditional')
        names = ast.literal_eval(node.test.comparators[0])
        if ast.literal_eval(node.body) != flags: raise ValueError('unexpected suffix')
        return names
    pic = group(condition, ['-fpic'])
    gp = group(condition.orelse, ['-fno-pic', '-Oz', '-mrelax'])
    if ast.literal_eval(condition.orelse.orelse) != [] or len(pic) != 4 or len(gp) != 5 or len(set(pic + gp)) != 9:
        raise ValueError('unexpected leaf partition')
    units = list(manifest['native_units'])
    parent = [u for u in units if u['curated_unit'] == literals['SOURCE']]
    if len(parent) != 1: raise ValueError('ninth parent not unique')
    units.append({'name': 'state-leaf-10402', 'curated_unit': literals['LEAF_PATH'], 'profile': parent[0]['profile']})
    result = {}
    for source in pic + gp:
        hits = [u for u in units if u['curated_unit'] == source]
        if len(hits) != 1: raise ValueError('leaf mapping not unique: ' + source)
        u = hits[0]
        for mode in ('c', 'cpp'):
            flags = manifest['code_profiles'][u['profile']][mode]
            suffix = ['-fpic'] if source in pic else ['-fno-pic', '-Oz', '-mrelax']
            result[(mode, u['name'])] = (u['profile'], flags + suffix)
    return result


def source_coverage(raw, root, mapping, expected):
    """Identify sources independently of output keys, without validating ordinary flags."""
    sources = {ntpath.join(root, path.replace('/', '\\')): unit for unit, path in mapping.items()}
    canonical_sources = {}
    for source, unit in sources.items():
        key = ntpath.normcase(ntpath.normpath(source))
        if key in canonical_sources:
            raise ValueError('canonical manifest source collision: ' + source)
        canonical_sources[key] = unit
    leaf_units = {unit for _, unit in expected}
    pattern = re.compile(re.escape(root) + r'\\build\\(c|cpp)\\([^\\/:]+)\\unit\.o$')
    seen, duplicates, mismatches = {}, [], []
    for line, raw_line in enumerate(raw.splitlines()[:298], 1):
        row = old.strict(raw_line)
        if not isinstance(row, list) or not row or not all(isinstance(x, str) for x in row):
            continue
        if '-c' not in row or row.count('-o') != 1:
            continue
        pos = row.index('-o') + 1
        match = pattern.fullmatch(row[pos]) if pos < len(row) else None
        if not match:
            continue
        positional = []
        i = 1
        while i < len(row):
            if row[i] in {'-o', '-MF', '-MT', '-x', '-mllvm'}:
                i += 2
            else:
                if not row[i].startswith('-'):
                    positional.append(row[i])
                i += 1
        if len(positional) != 1:
            continue
        mode, output_unit = match.groups()
        source_unit = sources.get(positional[0])
        if source_unit != output_unit:
            mismatches.append({'line': line, 'mode': mode, 'source_unit': source_unit,
                               'source': positional[0], 'output_unit': output_unit})
        # Canonicalization is only a collision detector, never an acceptance
        # rule: the lexical mismatch above still rejects every alias.
        collision_unit = canonical_sources.get(ntpath.normcase(ntpath.normpath(positional[0])))
        if collision_unit in leaf_units:
            key = (mode, collision_unit)
            if key in seen:
                duplicates.append({'line': line, 'first_line': seen[key], 'mode': mode, 'unit': collision_unit})
            else:
                seen[key] = line
    return duplicates, mismatches


def report(records):
    result = {'passed': False, 'status': 'INCOMPLETE', 'runs': {},
              'cross_run_valid': False, 'cross_run_differences': None, 'unresolved': [
        'ninth leaf remains unresolved: full support rewrite includes computed manifest digest, not reconstructed',
        'proposed conditional is in-memory only, not a historic child or authorization',
        'compiler identity, other units, link/objcopy, historical source bytes and provenance']}
    try:
        expected = derive()
        mapping = old.expected()
        for path, raw in records.items():
            analysis = prior.compare_options(raw, expected, mapping)
            root = analysis['receipt_root']
            source_duplicates, source_mismatches = source_coverage(raw, root, mapping, expected)
            compile_errors = []
            for line, raw_line in enumerate(raw.splitlines()[:298], 1):
                row = old.strict(raw_line)
                if isinstance(row, list) and row.count('-c') > 1:
                    compile_errors.append({'line': line, 'reason': 'expected exactly one -c', 'actual': row.count('-c')})
            for row in analysis['comparisons']:
                for field in ('expected', 'actual'):
                    row['normalized_' + field] = ['<RUN_ROOT>' + token[len(root):] if token.startswith(root + '\\') else token for token in row[field]]
                row['evidence_status'] = 'unresolved proposal' if row['unit'] == 'state-leaf-10402' else 'eight-leaf static expectation'
            result['runs'][path] = {'receipt_root': root,
                'leaves': analysis['comparisons'], 'duplicates': [x for x in analysis['duplicates'] if (x['mode'], x['unit']) in expected],
                'missing': [x for x in analysis['missing'] if (x['mode'], x['unit']) in expected],
                'all_duplicates': analysis['duplicates'], 'all_missing': analysis['missing'],
                'unexpected': analysis['unexpected'], 'compile_errors': compile_errors,
                'skipped': analysis['skipped'], 'position_errors': analysis['position_errors'],
                'source_duplicates': source_duplicates, 'source_mismatches': source_mismatches,
                'ninth_status': 'unresolved; conditional proposal only'}
        if len(result['runs']) == 2:
            runs = list(result['runs'].values())
            def keyed(run):
                return {(r['mode'], r['unit']): r['normalized_actual'] for r in run['leaves']}
            coverage_valid = all(
                not run['all_duplicates'] and not run['all_missing'] and not run['unexpected']
                and not run['compile_errors'] and not run['skipped']
                and not run['position_errors'] and not run['source_duplicates']
                and not run['source_mismatches'] and len(run['leaves']) == len(expected)
                and set(keyed(run)) == set(expected)
                for run in runs)
            result['cross_run_valid'] = coverage_valid
            if not coverage_valid:
                result['cross_run_status'] = 'invalid: incomplete or ambiguous coverage'
                result['cross_run_differences'] = None
            else:
                left, right = map(keyed, runs)
                result['cross_run_status'] = 'valid lexical comparison'
                result['cross_run_differences'] = [{'mode': k[0], 'unit': k[1], 'left': left.get(k), 'right': right.get(k)} for k in sorted(left.keys() | right.keys()) if left.get(k) != right.get(k)]
    except (OSError, ValueError, KeyError, IndexError, TypeError, SyntaxError, StopIteration) as exc:
        result['error'] = str(exc)
    return result


def main():
    try:
        records = {path: old.read_pin(ROOT / path, pin) for path, pin in old.PINS.items()}
        result = report(records)
    except (OSError, ValueError) as exc:
        result = {'passed': False, 'status': 'INCOMPLETE', 'runs': {},
                  'cross_run_valid': False, 'cross_run_differences': None, 'error': str(exc)}
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
