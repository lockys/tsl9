#!/usr/bin/env python3
"""Offline, incomplete join of reviewed receipt investigations."""
import hashlib
import json
import ntpath
from pathlib import Path
import sys
import types

ROOT = Path(__file__).resolve().parents[2]
HELPERS = {
    'leaf': ('experiments/v4160-nine-leaf-leaf-flags-audit/audit.py', '5af64b701983d5182acacd59dc9ad7498ceab6d267d84c5f8a4b47191619a849'),
    'data': ('experiments/v4160-nine-leaf-data-flags-audit/audit.py', '2699fbce511bf95d34a900c3a4ad5e85c19f8e36d871a0639596c66085c2b6b1'),
}

def helpers():
    buffers = {}
    for name, (path, pin) in HELPERS.items():
        raw = (ROOT / path).read_bytes()
        if hashlib.sha256(raw).hexdigest() != pin:
            raise ValueError('helper pin mismatch: ' + path)
        buffers[name] = raw
    result = {}
    for name, raw in buffers.items():
        module = types.ModuleType('reviewed_' + name)
        module.__file__ = str(ROOT / HELPERS[name][0])
        exec(compile(raw, module.__file__, 'exec'), module.__dict__)
        result[name] = module
    return result['leaf'], result['data']


def join(raw, ordinary, data, leaf, mapping, prior, leaf_helper, data_helper):
    """Join on identities and record lines; category inventories must be disjoint."""
    inventories = {'ordinary': set(ordinary), 'data': set(data), 'leaf': set(leaf)}
    names = list(inventories)
    overlaps = [{'categories': [a, b], 'keys': sorted(inventories[a] & inventories[b])}
                for i, a in enumerate(names) for b in names[i + 1:]
                if inventories[a] & inventories[b]]
    expected = {(mode, name) for mode in ('c', 'cpp') for name in mapping}
    missing_inventory = sorted(expected - set().union(*inventories.values()))
    extra_inventory = sorted(set().union(*inventories.values()) - expected)
    oa = prior.compare_options(raw, ordinary, mapping)
    da = data_helper.compare(raw, data, set(mapping))
    la = prior.compare_options(raw, leaf, mapping)
    sd, sm = leaf_helper.source_coverage(raw, oa['receipt_root'], mapping, leaf)
    categories = {'ordinary': oa['comparisons'], 'data': da['comparisons'], 'leaf': la['comparisons']}
    bykey, byline, errors = {}, {}, []
    for category, rows in categories.items():
        for row in rows:
            key = (row['mode'], row['unit'])
            line = row['line']
            if key in bykey:
                errors.append({'reason': 'duplicate or cross-category identity', 'key': key, 'line': line, 'first': bykey[key]})
            else:
                bykey[key] = {'category': category, 'line': line}
            if line in byline:
                errors.append({'reason': 'cross-category record overlap', 'line': line, 'categories': [byline[line], category]})
            else:
                byline[line] = category
            if key not in inventories[category]:
                errors.append({'reason': 'misclassification', 'key': key, 'category': category, 'line': line})
            if not row['match']:
                errors.append({'reason': 'argv mismatch', 'key': key, 'category': category, 'line': line, 'guards': row['guards']})
    missing = sorted(expected - set(bykey))
    if missing:
        errors.append({'reason': 'missing identities', 'keys': missing})
    if overlaps or missing_inventory or extra_inventory:
        errors.append({'reason': 'category inventory partition', 'overlaps': overlaps, 'missing': missing_inventory, 'extra': extra_inventory})
    for label, value in [('ordinary_skipped', oa['skipped']), ('unexpected', oa['unexpected']), ('duplicates', oa['duplicates']), ('position_errors', oa['position_errors']), ('data_errors', da['errors']), ('source_duplicates', sd), ('source_mismatches', sm)]:
        if value:
            errors.append({'reason': label, 'details': value})
    for i, line in enumerate(raw.splitlines()[:298], 1):
        row = prior.old.strict(line)
        if not isinstance(row, list) or row.count('-c') != 1:
            errors.append({'reason': 'compile marker count', 'line': i})
    root = oa['receipt_root']
    merged = []
    for category, rows in categories.items():
        for row in rows:
            actual = row['actual']
            merged.append({'mode': row['mode'], 'unit': row['unit'], 'line': row['line'], 'category': category,
                           'match': row['match'], 'guards': row['guards'],
                           'normalized_actual': ['<RUN_ROOT>' + x[len(root):] if x.startswith(root + '\\') else x for x in actual]})
    return {'counts': {k: len(v) for k, v in categories.items()}, 'inventory_counts': {k: len(v) for k, v in inventories.items()},
            'inventory_overlaps': overlaps, 'inventory_missing': missing_inventory, 'inventory_extra': extra_inventory,
            'coverage_valid': not errors and len(byline) == 298 and len(bykey) == 298,
            'errors': errors, 'results': sorted(merged, key=lambda x: (x['mode'], x['unit']))}


def report(records):
    result = {'passed': False, 'status': 'INCOMPLETE', 'runs': {}, 'unresolved': [
        'ordinary and data jobs and ninth-leaf full AST patch are not proven',
        'ninth conditional is a proposal only; historical provenance, compiler identity, link and objcopy remain unresolved']}
    try:
        lh, dh = helpers()
        prior, old = lh.prior, lh.old
        ordinary = prior.ordinary_expected()
        leaf = lh.derive()
        snapshot = {p: dh.pin(p, h) for p, h in dh.PINS.items()}
        data = dh.derive(*(snapshot[p] for p in dh.PINS))
        mapping = old.expected()
        # The ordinary audit excludes any name containing 'leaf' even when the
        # conditional gives it no special suffix. Recover only these manifest
        # profiles as a distinct, explicitly provisional category.
        manifest = old.strict(old.read_pin(old.EIGHT / 'src/source-build-manifest.json', 'f3414bb6b71720b9a3ef1eacd93744d5a6eeda304cd7b5a05cf36cb80894203f'))
        omitted = {(mode, u['name']): (u['profile'], manifest['code_profiles'][u['profile']][mode])
                   for u in manifest['native_units'] if 'leaf' in u['name']
                   for mode in ('c', 'cpp') if (mode, u['name']) not in leaf and (mode, u['name']) not in ordinary}
        ordinary.update(omitted)
        result['ordinary_name_excluded_recovered'] = sorted(omitted)
        for path, raw in records.items():
            result['runs'][path] = join(raw, ordinary, data, leaf, mapping, prior, lh, dh)
        if len(result['runs']) == 2 and all(r['coverage_valid'] for r in result['runs'].values()):
            a, b = result['runs'].values()
            left = {(x['mode'], x['unit']): x['normalized_actual'] for x in a['results']}
            right = {(x['mode'], x['unit']): x['normalized_actual'] for x in b['results']}
            result['cross_run_differences'] = [{'key': k, 'left': left[k], 'right': right[k]} for k in sorted(left) if left[k] != right[k]]
        else:
            result['cross_run_differences'] = None
    except (OSError, ValueError, KeyError, TypeError, IndexError, SyntaxError, StopIteration) as exc:
        result['error'] = str(exc)
    return result


def main():
    try:
        lh, _ = helpers()
        records = {p: lh.old.read_pin(ROOT / p, h) for p, h in lh.old.PINS.items()}
        result = report(records)
    except (OSError, ValueError) as exc:
        result = {'passed': False, 'status': 'INCOMPLETE', 'error': str(exc)}
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
