#!/usr/bin/env python3
"""Incomplete, read-only preliminary receipt; never an approval."""
import hashlib
import json
import re
from pathlib import Path, PureWindowsPath
import sys

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'experiments/v4160-nine-leaf-build-attempt/run-normal-03/argv.jsonl': '8b1fbacd6e6f132d8d2f7be6f3b298df9c30d264fdcb3d2bdeae5eb43f81a1f5',
    'experiments/v4160-nine-leaf-build-attempt/run-O-02/argv.jsonl': '21013195622d69b6e797fa2f62ffafecc9fb21d43a39354ebd32f9016720d4b3',
    'experiments/v4160-eight-leaf-aggregate/run-work-01/tree/src/source-build-manifest.json': 'f3414bb6b71720b9a3ef1eacd93744d5a6eeda304cd7b5a05cf36cb80894203f',
}


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key: ' + key)
        result[key] = value
    return result


def strict_json(raw):
    def reject_constant(value):
        raise ValueError('invalid JSON constant: ' + value)
    return json.loads(raw.decode('utf-8', 'strict'), object_pairs_hook=unique_pairs,
                      parse_constant=reject_constant)


def load_jsonl(raw):
    if not raw or not raw.endswith(b'\n'):
        raise ValueError('empty JSONL or missing final LF')
    records = []
    for number, line in enumerate(raw.split(b'\n')[:-1], 1):
        if not line.strip():
            raise ValueError(f'blank JSONL line {number}')
        try:
            record = strict_json(line)
        except (ValueError, UnicodeError) as exc:
            raise ValueError(f'line {number}: {exc}') from exc
        if not isinstance(record, list) or not record or any(not isinstance(x, str) or not x or '\0' in x for x in record):
            raise ValueError(f'line {number}: expected nonempty argv string array')
        records.append(record)
    return records


def pinned(path, pin):
    raw = path.read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    if actual != pin:
        raise ValueError(f'local receipt mismatch: {path}: {actual}')
    return raw


def suffix(path, root):
    # Lexical validation only: never resolve or inspect historical paths.
    if not re.fullmatch(r'[A-Za-z]:\\[^/]+', path) or any(p in ('', '.', '..') for p in path[3:].split('\\')):
        raise ValueError('invalid absolute Windows path: ' + path)
    prefix = root + '\\'
    if not path.startswith(prefix):
        raise ValueError('path outside recorded root: ' + path)
    return path[len(prefix):].replace('\\', '/')


def analyze(raw, manifest):
    records = load_jsonl(raw)
    if len(records) != 306:
        raise ValueError('record count: expected 306')
    first = records[0]
    if first.count('-o') != 1 or first.index('-o') + 1 >= len(first):
        raise ValueError('line 1: invalid -o')
    output = first[first.index('-o') + 1]
    match = re.fullmatch(r'([A-Za-z]:\\[^/]*?\\v4160-nine-leaf-[A-Za-z0-9_-]+)\\build\\c\\init-mask\\unit\.o', output)
    if not match:
        raise ValueError('line 1: invalid recorded root')
    root = match.group(1)
    expected = {u['name']: u['curated_unit'] for u in manifest['native_units'] + manifest['native_data_units']}
    rows = []
    seen = {'c': set(), 'c++': set()}
    sources = {'c': set(), 'c++': set()}
    differences = []
    for index, argv in enumerate(records[:298], 1):
        def fail(message):
            raise ValueError(f'line {index}: {message}')
        if argv.count('-c') != 1:
            fail('expected exactly one -c')
        if argv.count('-o') != 1 or argv.index('-o') != len(argv) - 2:
            fail('expected exactly one trailing -o output')
        if argv.count('-x') != 1 or argv.index('-x') + 1 >= len(argv):
            fail('expected exactly one -x language')
        lang = argv[argv.index('-x') + 1]
        if lang not in seen:
            fail('wrong language')
        src = suffix(argv[-3], root)
        obj = suffix(argv[-1], root)
        prefix = 'build/' + ('c' if lang == 'c' else 'cpp') + '/'
        if not obj.startswith(prefix) or not obj.endswith('/unit.o') or obj.count('/') != 3:
            fail('wrong output or language')
        unit = obj[len(prefix):-len('/unit.o')]
        if obj in seen[lang]:
            fail('duplicate compile output')
        seen[lang].add(obj)
        sources[lang].add(src)
        expected_src = expected.get(unit)
        if expected_src is None:
            differences.append({'line': index, 'unit': unit, 'source': src, 'reason': 'unresolved: absent from eight-leaf expected'})
        elif src != 'tree/' + expected_src:
            fail('wrong source for baseline unit ' + unit)
        rows.append({'line': index, 'language': lang, 'source': src, 'object': obj})
    for lang in seen:
        if len(seen[lang]) != 149:
            raise ValueError('compile count for ' + lang + ': expected 149')
        for unit in expected:
            obj = 'build/' + ('c' if lang == 'c' else 'cpp') + '/' + unit + '/unit.o'
            if obj not in seen[lang]:
                differences.append({'language': lang, 'unit': unit, 'reason': 'missing baseline output'})
    return {'rows': rows, 'counts': {lang: {'entries': sum(r['language'] == lang for r in rows),
                'unique_outputs': len(seen[lang]), 'unique_sources': len(sources[lang])} for lang in seen},
            'unresolved_differences': differences}


def main():
    result = {'passed': False, 'status': 'INCOMPLETE', 'local_receipts_not_trust_roots': True,
              'runs': {}, 'unverified': ['source/compile/object/link association', 'option forms and flags',
                                        'expected derived policy', 'record mutation matrix',
                                        'existence or contents of historical tree and objects']}
    try:
        manifest = strict_json(pinned(ROOT / list(PINS)[2], PINS[list(PINS)[2]]))
        analyses = []
        for name, pin in PINS.items():
            raw = pinned(ROOT / name, pin)
            if name.endswith('argv.jsonl'):
                records = load_jsonl(raw)
                counts = {}
                for record in records:
                    tool = PureWindowsPath(record[0]).name.lower()
                    counts[tool] = counts.get(tool, 0) + 1
                analysis = analyze(raw, manifest)
                analyses.append(analysis)
                result['runs'][name] = {'records': len(records), 'untrusted_recorded_tool_basenames': counts, **analysis}
            else:
                manifest = strict_json(raw)
                result['eight_manifest'] = {'native_units': len(manifest['native_units']),
                                            'native_data_units': len(manifest['native_data_units'])}
        if len(analyses) == 2:
            a, b = analyses
            result['cross_run_row_differences'] = [
                {'normal': x, 'optimized': y} for x, y in zip(a['rows'], b['rows']) if x != y]
            result['unverified'].append('eight-leaf manifest is not an independently pinned seven-leaf plus nine-unit policy; extra units unresolved')
    except (OSError, ValueError, KeyError, TypeError) as exc:
        result['error'] = str(exc)
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
