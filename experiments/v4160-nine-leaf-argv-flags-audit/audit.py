#!/usr/bin/env python3
"""Reproducible static investigation, deliberately not an argv authorization."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / 'experiments/v4160-nine-leaf-argv-policy/audit.py'
spec = importlib.util.spec_from_file_location('previous_policy', OLD)
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)


EIGHT_SUPPORT_PIN = '9442f18c7072f1ba9ebfbf409d8051d0678e56ea60af71fa112b268bf55f574d'


def investigate(eight_support=None):
    inventory = old.strict(old.read_pin(old.PINFILE, '6781d1b22060dc2c068e7a0f603b156c2e81769711826361687c255d288cc348'))
    # Eight support hash is a local observation, not a provenance claim.
    # The eight tree's snapshot refers to the earlier seven-leaf support file.
    paths = [('seven', old.BASE, inventory['scripts/source-build-support.py']),
             ('eight', old.EIGHT, EIGHT_SUPPORT_PIN)]
    result = {}
    for label, base, pin in paths:
        raw = eight_support if label == 'eight' and eight_support is not None else old.read_pin(base / 'scripts/source-build-support.py', pin)
        tree = ast.parse(raw.decode('utf-8'))
        functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
        result[label] = {'sha256': hashlib.sha256(raw).hexdigest(),
                         'command_ast': ast.dump(functions['command'], include_attributes=False),
                         'data_flags_ast': ast.dump(functions['data_flags'], include_attributes=False)}
    return result


def ordinary_expected(eight_support=None):
    """Interpret only the pinned command return's profile and conditional AST nodes."""
    manifest = old.strict(old.read_pin(old.EIGHT / 'src/source-build-manifest.json', 'f3414bb6b71720b9a3ef1eacd93744d5a6eeda304cd7b5a05cf36cb80894203f'))
    raw = eight_support if eight_support is not None else old.read_pin(old.EIGHT / 'scripts/source-build-support.py', EIGHT_SUPPORT_PIN)
    # Pin and inspect the patch, but do not execute the historical probe.
    probe = old.read_pin(ROOT / 'experiments/v4160-nine-leaf-build-attempt/probe.py', 'c25bf85805d0cd03edf665a6905b937ae71bb5854eb57bc3f9ef7e5fe3c86d1c')
    if b"\"'\"+audit.LEAF+\"') else []\"" not in probe:
        raise ValueError('nine leaf patch expression missing')
    tree = ast.parse(raw.decode('utf-8'))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'command')
    ret = next(n.value for n in fn.body if isinstance(n, ast.Return))
    if not isinstance(ret, ast.List) or len(ret.elts) != 12:
        raise ValueError('unsupported command shape')
    def same(node, expression):
        return ast.dump(node, include_attributes=False) == ast.dump(ast.parse(expression, mode='eval').body, include_attributes=False)
    if not same(ret.elts[0], "tools['clang']"):
        raise ValueError('unsupported compiler expression')
    tail = "['-c', '-MD', '-MF', folder / 'unit.d', '-MT', 'unit.o', source, '-o', folder / 'unit.o']"
    if ast.dump(ast.List(elts=ret.elts[3:], ctx=ast.Load())) != ast.dump(ast.parse(tail, mode='eval').body):
        raise ValueError('unsupported command tail')
    assignments = [n for n in fn.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'source']
    if len(assignments) != 1 or not same(assignments[0].value, "ROOT / unit['curated_unit']"):
        raise ValueError('unsupported source expression')
    jobs_raw = old.read_pin(old.EIGHT / 'scripts/verify-source-aggregate.py', '0c087b410c1530e2f1080d0621e0904d297948b917f4e12add4230e70cdde070')
    jobs = ast.parse(jobs_raw.decode('utf-8'))
    compile_one = next(n for n in jobs.body if isinstance(n, ast.FunctionDef) and n.name == 'compile_one')
    folder = [n for n in compile_one.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'folder']
    if len(folder) != 1 or not same(folder[0].value, "out / mode / unit['name']"):
        raise ValueError('unsupported jobs folder expression')
    if b"'--out', str(temp / 'build')" not in probe:
        raise ValueError('unsupported build output expression')
    profile, conditional = ret.elts[1:3]
    expected_profile = ast.parse("_manifest['code_profiles'][unit['profile']][mode]", mode='eval').body
    if not isinstance(profile, ast.Starred) or ast.dump(profile.value) != ast.dump(expected_profile) or not isinstance(conditional, ast.Starred):
        raise ValueError('unsupported profile expression')
    def branch(node, source):
        if isinstance(node, ast.List):
            return ast.literal_eval(node)
        if isinstance(node, ast.IfExp) and isinstance(node.test, ast.Compare):
            test = node.test
            if ast.dump(test.left) != ast.dump(ast.parse("unit['curated_unit']", mode='eval').body) or len(test.ops) != 1 or not isinstance(test.ops[0], ast.In) or len(test.comparators) != 1:
                raise ValueError('unsupported leaf condition')
            choices = ast.literal_eval(test.comparators[0])
            return branch(node.body if source in choices else node.orelse, source)
        raise ValueError('unsupported leaf expression')
    result = {}
    for unit in manifest['native_units']:
        # Limit this audit to ordinary units, not any leaf or unproven scheduling.
        extra = branch(conditional.value, unit['curated_unit'])
        if extra or 'leaf' in unit['name']:
            continue
        for mode in ('c', 'cpp'):
            flags = manifest['code_profiles'][unit['profile']][mode]
            if not isinstance(flags, list) or not all(isinstance(x, str) for x in flags):
                raise ValueError('invalid profile flags')
            result[(mode, unit['name'])] = (unit['profile'], flags)
    return result


def compare_options(raw, expected, mapping):
    """Compare complete lexical argv against the requested strict shape.

    The root is an untrusted receipt-derived lexical anchor, not an identity pin.
    """
    import difflib
    import ntpath
    import re
    rows = [old.strict(line) for line in raw.splitlines()]
    pattern = re.compile(r'^([A-Za-z]:\\(?:[^\\/:]+\\)*v4160-nine-leaf-[A-Za-z0-9_-]+)\\build\\(c|cpp)\\([^\\/:]+)\\unit\.o$')
    def valid_root(value):
        return ntpath.isabs(value) and ntpath.normpath(value) == value and all(part not in ('.', '..') for part in value.split('\\'))
    root = None
    for row in rows[:298]:
        if isinstance(row, list) and row.count('-o') == 1:
            pos = row.index('-o') + 1
            arg = row[pos] if pos < len(row) else None
            match = pattern.fullmatch(arg) if isinstance(arg, str) else None
            if match and valid_root(match.group(1)):
                root = match.group(1)
        if root:
            break
    if root is None:
        raise ValueError('no valid lexical run root')
    comparisons, skipped, unexpected, duplicates, nonordinary = [], [], [], [], []
    seen = {}
    expected_keys = {(mode, unit) for mode in ('c', 'cpp') for unit in mapping}
    position_errors = []
    if len(rows) != 306:
        position_errors.append({'reason': 'record count', 'expected': 306, 'actual': len(rows)})
    tail_types = ['llvm-objcopy.exe', 'llvm-objcopy.exe', 'ld.lld.exe', 'ld.lld.exe'] * 2
    for number, row in enumerate(rows, 1):
        if number <= 298:
            if not isinstance(row, list) or '-c' not in row:
                position_errors.append({'line': number, 'reason': 'expected compile record', 'actual': row})
        else:
            executable = ntpath.basename(row[0]).lower() if isinstance(row, list) and row and isinstance(row[0], str) else None
            if isinstance(row, list) and '-c' in row:
                reason = 'compile after 298'
            elif number > 306 or executable != tail_types[number - 299]:
                reason = 'unexpected record'
            else:
                continue
            position_errors.append({'line': number, 'reason': reason, 'actual': row})
    for number, row in enumerate(rows[:298], 1):
        if not isinstance(row, list) or not all(isinstance(x, str) for x in row) or not row:
            skipped.append({'line': number, 'reason': 'invalid argv'})
            continue
        if '-c' not in row:
            skipped.append({'line': number, 'reason': 'expected compile record'})
            continue
        if row.count('-o') != 1:
            skipped.append({'line': number, 'reason': 'expected exactly one -o'})
            continue
        pos = row.index('-o') + 1
        m = pattern.fullmatch(row[pos]) if pos < len(row) else None
        if not m or not valid_root(m.group(1)):
            skipped.append({'line': number, 'reason': 'invalid -o output path'})
            continue
        if m.group(1) != root:
            skipped.append({'line': number, 'reason': 'output root differs from selected run root'})
            continue
        # Only the known operand-taking options are interpreted; other flags remain
        # unresolved. Bare tokens outside these operands are positional inputs.
        operands = {'-o', '-MF', '-MT', '-x', '-mllvm'}
        positional = []
        i = 1
        while i < len(row):
            if row[i] in operands:
                i += 2
            else:
                if not row[i].startswith('-'):
                    positional.append(row[i])
                i += 1
        if len(positional) != 1:
            skipped.append({'line': number, 'reason': 'expected exactly one positional source', 'actual': positional})
            continue
        key = (m.group(2), m.group(3))
        if key not in expected_keys:
            unexpected.append({'line': number, 'mode': key[0], 'unit': key[1]})
            continue
        if key in seen:
            duplicates.append({'line': number, 'first_line': seen[key], 'mode': key[0], 'unit': key[1]})
        else:
            seen[key] = number
        if key not in expected:
            nonordinary.append({'line': number, 'mode': key[0], 'unit': key[1], 'flags_verified': False})
            continue
        profile, flags = expected[key]
        source = ntpath.join(root, mapping[key[1]].replace('/', '\\'))
        output = ntpath.join(root, 'build', key[0], key[1], 'unit.o')
        dependency = ntpath.join(root, 'build', key[0], key[1], 'unit.d')
        wanted = [row[0]] + flags + ['-c', '-MD', '-MF', dependency, '-MT', 'unit.o', source, '-o', output]
        changes = []
        for tag, i, j, k, l in difflib.SequenceMatcher(a=wanted, b=row, autojunk=False).get_opcodes():
            if tag != 'equal':
                changes.append({'reason': {'replace': 'argv replaced', 'delete': 'argv missing', 'insert': 'extra argv'}[tag],
                                'expected_index': i, 'actual_index': k, 'expected': wanted[i:j], 'actual': row[k:l]})
        comparisons.append({'line': number, 'mode': key[0], 'unit': key[1], 'profile': profile,
                            'expected': wanted, 'actual': row, 'match': not changes, 'guards': changes})
    missing = [{'mode': mode, 'unit': unit} for mode, unit in sorted(expected_keys - set(seen))]
    return {'receipt_root': root, 'comparisons': comparisons, 'skipped': skipped,
            'unexpected': unexpected, 'duplicates': duplicates, 'missing': missing,
            'nonordinary_unresolved': nonordinary, 'nonordinary_unresolved_count': len(nonordinary),
            'position_errors': position_errors,
            'key_set_exactly_once': not (skipped or unexpected or duplicates or missing),
            'all_match': bool(comparisons) and all(x['match'] for x in comparisons) and not (skipped or unexpected or duplicates or missing or position_errors)}


def report(records):
    result = {'passed': False, 'status': 'INCOMPLETE', 'runs': {},
              'unresolved': ['data_flags, leaf and extra unit option sequences remain unresolved',
                             'nine-leaf rewrite and ordinary versus leaf scheduling require a bounded static proof',
                             'compiler path local lexical pin and full argv matching',
                             'link/objcopy records 299-306', 'historical provenance and file contents',
                             'full tree declaration verification']}
    try:
        support = old.read_pin(old.EIGHT / 'scripts/source-build-support.py', EIGHT_SUPPORT_PIN)
        result['static_investigation'] = investigate(support)
        mapping = old.expected()
        expected_options = ordinary_expected(support)
        for path, raw in records.items():
            result['runs'][path] = {'ordinary_options': compare_options(raw, expected_options, mapping)}
            try:
                result['runs'][path]['previous_path_analysis'] = old.analyze(raw, mapping)
            except (ValueError, KeyError, IndexError, TypeError) as exc:
                result['runs'][path]['previous_path_analysis_error'] = str(exc)
        if len(result['runs']) == 2:
            paths = list(result['runs'])
            a, b = (result['runs'][p]['ordinary_options'] for p in paths)
            def indexed(run):
                root = run['receipt_root']
                return {(x['mode'], x['unit']): [('<RUN_ROOT>' + v[len(root):]) if v.startswith(root + '\\') else v for v in x['actual']] for x in run['comparisons']}
            left, right = indexed(a), indexed(b)
            differences = [{'mode': key[0], 'unit': key[1], 'left': left.get(key), 'right': right.get(key)}
                           for key in sorted(set(left) | set(right)) if left.get(key) != right.get(key)]
            result['cross_run'] = {'runs': paths, 'root_normalization_only': True, 'differences': differences,
                                   'note': 'Lexical comparison only; differences are not used to change expectations.'}
    except (OSError, ValueError, KeyError, IndexError, TypeError, SyntaxError) as exc:
        result['error'] = str(exc)
    return result


def main():
    try:
        records = {p: old.read_pin(ROOT / p, pin) for p, pin in old.PINS.items()}
        result = report(records)
    except (OSError, ValueError) as exc:
        result = {'passed': False, 'status': 'INCOMPLETE', 'error': str(exc), 'runs': {},
                  'unresolved': ['historical input pin verification failed']}
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
