#!/usr/bin/env python3
"""Fail-closed in-memory proposal model; no candidate is emitted or approved."""
import copy
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'src/source-manifest.json': '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
    'src/source-build-manifest.json': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
    'experiments/v4160-a968-manifest-delta-spec/proposal.json': '2d3cd5d5bce42241592adc20bc72e6e84c54caf981822e4b77a5b8ce9eb54332',
}


def parse(raw):
    def pairs(items):
        d = {}
        for k, v in items:
            if k in d:
                raise ValueError('duplicate key: ' + k)
            d[k] = v
        return d
    def finite(s):
        f = float(s)
        if not math.isfinite(f):
            raise ValueError('nonfinite number')
        return f
    def constant(s):
        raise ValueError('nonfinite number: ' + s)
    return json.loads(raw, object_pairs_hook=pairs, parse_float=finite, parse_constant=constant)


def equal(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return list(a) == list(b) and all(equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    return a == b


def inputs():
    objects = []
    for path, pin in PINS.items():
        raw = (ROOT / path).read_bytes()
        if hashlib.sha256(raw).hexdigest() != pin:
            raise ValueError('pin mismatch: ' + path)
        objects.append(parse(raw))
    return objects


def construct(source, build, p):
    s, b = copy.deepcopy(source), copy.deepcopy(build)
    i, j = p['source_file_index'], p['source_unit_index']
    if not equal(s['files'][i], p['derived_record']['derived_provenance']['original_record']):
        raise ValueError('original record mismatch')
    if p['profile_name'] in b['code_profiles']:
        raise ValueError('profile collision')
    s['files'][i] = copy.deepcopy(p['derived_record'])
    s['files'].insert(i + 1, copy.deepcopy(p['leaf_record']))
    s['native_units'].insert(j + 1, copy.deepcopy(p['leaf_unit']))
    b['files'][i] = {'destination': p['derived_record']['destination'], 'sha256': p['derived_record']['sha256']}
    b['files'].insert(i + 1, {k: p['leaf_record'][k] for k in ('destination', 'sha256')})
    b['native_units'].insert(j + 1, {k: p['leaf_unit'][k] for k in ('name', 'curated_unit', 'profile')})
    b['code_profiles'][p['profile_name']] = copy.deepcopy(p['profile'])
    return s, b


def guard(source_raw, build_raw, source, build, p):
    """Independently remove exactly the specified additions, compare whole baselines."""
    s, b = parse(source_raw), parse(build_raw)
    i, j = p['source_file_index'], p['source_unit_index']
    def require(condition, label):
        if not condition:
            raise ValueError(label)
    try:
        require(equal(s['files'][i], p['derived_record']), 'source replacement')
        require(equal(s['files'][i + 1], p['leaf_record']), 'source leaf')
        require(equal(s['native_units'][j + 1], p['leaf_unit']), 'source unit')
        require(equal(b['files'][i], {'destination': p['derived_record']['destination'], 'sha256': p['derived_record']['sha256']}), 'build replacement')
        require(equal(b['files'][i + 1], {k: p['leaf_record'][k] for k in ('destination', 'sha256')}), 'build leaf')
        require(equal(b['native_units'][j + 1], {k: p['leaf_unit'][k] for k in ('name', 'curated_unit', 'profile')}), 'build unit')
        require(equal(b['code_profiles'][p['profile_name']], p['profile']), 'profile')
        s['files'][i] = copy.deepcopy(p['derived_record']['derived_provenance']['original_record'])
        del s['files'][i + 1], s['native_units'][j + 1]
        b['files'][i] = copy.deepcopy(build['files'][i])
        del b['files'][i + 1], b['native_units'][j + 1], b['code_profiles'][p['profile_name']]
        require(equal(s, source), 'source baseline exact comparison')
        require(equal(b, build), 'build baseline exact comparison')
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError('candidate structure') from exc


def encode(x):
    return (json.dumps(x, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')


def main():
    source, build, proposal = inputs()
    s, b = construct(source, build, proposal)
    guard(encode(s), encode(b), source, build, proposal)
    print(json.dumps({'passed': False, 'in_memory_model': True, 'generator_entered': False,
                      'reason': 'complete isolated tree dependencies lack independently pinned provenance; no safe tree prepared',
                      'approved': False}))
    return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print(json.dumps({'passed': False, 'error': str(exc), 'approved': False}), file=sys.stderr)
        sys.exit(1)
