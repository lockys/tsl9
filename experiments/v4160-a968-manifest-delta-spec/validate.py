#!/usr/bin/env python3
"""Read-only proposal conformance, not approval or a generator."""
import copy
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PROPOSAL_PIN = '2d3cd5d5bce42241592adc20bc72e6e84c54caf981822e4b77a5b8ce9eb54332'
GUARD_PIN = '55feba686ccdb7f64ca4365697dc0294daa67a1118a34b5239668f8e91c6a8e8'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def parse(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, 'duplicate key: ' + key)
            result[key] = value
        return result
    def number(s):
        v = float(s)
        need(math.isfinite(v), 'non-finite number')
        return v
    def constant(s):
        raise ValueError('non-finite number: ' + s)
    return json.loads(raw, object_pairs_hook=pairs, parse_float=number, parse_constant=constant)


def same(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def expected():
    raw = (HERE / 'proposal.json').read_bytes()
    need(sha(raw) == PROPOSAL_PIN, 'proposal pin')
    spec = parse(raw)
    guard_path = ROOT / 'experiments/v4160-a968-data-spec-baseline/guard.py'
    need(sha(guard_path.read_bytes()) == GUARD_PIN, 'baseline guard pin')
    module = importlib.util.spec_from_file_location('baseline_guard', guard_path)
    guard = importlib.util.module_from_spec(module)
    module.loader.exec_module(guard)
    source, build, data = guard.load_inputs()
    guard.compare_data(source, build, data)
    original = spec['derived_record']['derived_provenance']['original_record']
    provenance = spec['derived_record']['derived_provenance']
    i, j = spec['source_file_index'], spec['source_unit_index']
    need(same(source['files'][i], original), 'original record')
    origin = (ROOT / original['origin']).read_bytes()
    need(sha(origin) == original['origin_sha256'], 'original source pin')
    receipt = (ROOT / provenance['receipt']).read_bytes()
    need(sha(receipt) == provenance['receipt_sha256'], 'receipt pin')
    parse(receipt)
    old = provenance['old'].encode(); new = provenance['new'].encode()
    start = provenance['start_marker'].encode(); end = provenance['end_marker'].encode()
    need(origin.count(old) == origin.count(start) == origin.count(end) == 1, 'unique replacement')
    need(origin.index(start) + len(old) == origin.index(end), 'replacement boundary')
    derived = origin.replace(old, new, 1)
    need(sha(derived) == spec['derived_record']['sha256'], 'derived pin')
    need((ROOT / 'experiments/v4160-a968-derived-schema/derived-origin.c').read_bytes() == derived, 'derived snapshot')
    leaf = spec['leaf_record']
    need(sha((ROOT / leaf['origin']).read_bytes()) == leaf['origin_sha256'] == leaf['sha256'], 'leaf pin')
    name = spec['profile_name']
    need(name not in build['code_profiles'], 'profile collision')
    need(all(u['profile'] != name for u in source['native_units']), 'source profile collision')
    s = copy.deepcopy(source); b = copy.deepcopy(build)
    s['files'][i] = spec['derived_record']; s['files'].insert(i + 1, leaf)
    s['native_units'].insert(j + 1, spec['leaf_unit'])
    b['files'][i] = {'destination': original['destination'], 'sha256': spec['derived_record']['sha256']}
    b['files'].insert(i + 1, {'destination': leaf['destination'], 'sha256': leaf['sha256']})
    unit = spec['leaf_unit']
    b['native_units'].insert(j + 1, {k: unit[k] for k in ('name', 'curated_unit', 'profile')})
    b['code_profiles'][name] = spec['profile']
    return s, b


def validate(source_raw, build_raw):
    source = parse(source_raw); build = parse(build_raw)
    expected_source, expected_build = expected()
    need(same(source, expected_source), 'source candidate differs')
    need(same(build, expected_build), 'build candidate differs')


def main():
    if len(sys.argv) != 3:
        raise ValueError('usage: validate.py SOURCE_CANDIDATE BUILD_CANDIDATE')
    validate(Path(sys.argv[1]).read_bytes(), Path(sys.argv[2]).read_bytes())
    print('CONFORMS to unapproved proposal; no authorization or generator evidence')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, IndexError) as exc:
        print('FAIL: ' + str(exc), file=sys.stderr)
        sys.exit(1)
