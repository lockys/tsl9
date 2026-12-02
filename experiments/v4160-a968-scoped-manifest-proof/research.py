#!/usr/bin/env python3
"""Offline format research only; never authorizes or emits a candidate."""
import copy
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
SOURCE_PIN = '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479'
BUILD_PIN = '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739'
PROPOSAL_PIN = '2d3cd5d5bce42241592adc20bc72e6e84c54caf981822e4b77a5b8ce9eb54332'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def parse(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('duplicate key: ' + key)
            result[key] = value
        return result

    def number(text):
        value = float(text)
        if not math.isfinite(value):
            raise ValueError('nonfinite number')
        return value

    def constant(text):
        raise ValueError('nonfinite number')

    return json.loads(raw, object_pairs_hook=pairs, parse_float=number, parse_constant=constant)


def identical(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(identical(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(identical(x, y) for x, y in zip(a, b))
    return a == b


def pinned(raw, pin, label):
    if digest(raw) != pin:
        raise ValueError('pin mismatch: ' + label)
    return parse(raw)


def model(source_raw, build_raw, proposal_raw):
    """Construct an in-memory format model, not a candidate or trust decision."""
    source = pinned(source_raw, SOURCE_PIN, 'source baseline')
    build = pinned(build_raw, BUILD_PIN, 'build baseline')
    p = pinned(proposal_raw, PROPOSAL_PIN, 'proposal')
    i, j = p['source_file_index'], p['source_unit_index']
    original = p['derived_record']['derived_provenance']['original_record']
    if not identical(source['files'][i], original):
        raise ValueError('original record mismatch')
    if p['profile_name'] in build['code_profiles']:
        raise ValueError('profile collision')
    source = copy.deepcopy(source)
    build = copy.deepcopy(build)
    source['files'][i] = p['derived_record']
    source['files'].insert(i + 1, p['leaf_record'])
    source['native_units'].insert(j + 1, p['leaf_unit'])
    build['files'][i] = {'destination': original['destination'], 'sha256': p['derived_record']['sha256']}
    leaf = p['leaf_record']
    build['files'].insert(i + 1, {'destination': leaf['destination'], 'sha256': leaf['sha256']})
    unit = p['leaf_unit']
    build['native_units'].insert(j + 1, {k: unit[k] for k in ('name', 'curated_unit', 'profile')})
    build['code_profiles'][p['profile_name']] = p['profile']
    return source, build


def matches(candidate_source, candidate_build, expected):
    return (identical(parse(candidate_source), expected[0]),
            identical(parse(candidate_build), expected[1]))


def compare(source_path, build_path, expected):
    s = source_path.read_bytes()
    b = build_path.read_bytes()
    try:
        source = parse(s)
    except (ValueError, UnicodeError) as exc:
        raise ValueError('invalid source JSON: ' + str(exc)) from exc
    try:
        build = parse(b)
    except (ValueError, UnicodeError) as exc:
        raise ValueError('invalid build JSON: ' + str(exc)) from exc
    print('source sha256:', digest(s), 'format matches proposal:', identical(source, expected[0]))
    print('build sha256: ', digest(b), 'format matches proposal:', identical(build, expected[1]))


def main():
    if len(sys.argv) != 3 and sys.argv[1:] != ['--scan']:
        raise ValueError('usage: research.py EXISTING_SOURCE EXISTING_BUILD | --scan')
    source = (ROOT / 'src/source-manifest.json').read_bytes()
    build = (ROOT / 'src/source-build-manifest.json').read_bytes()
    proposal = (ROOT / 'experiments/v4160-a968-manifest-delta-spec/proposal.json').read_bytes()
    expected = model(source, build, proposal)
    if sys.argv[1:] == ['--scan']:
        pattern = 'experiments/v4160-a968*/**/src/source-manifest.json'
        candidates = sorted(ROOT.glob(pattern))
        print('restricted glob:', pattern)
        print('source candidates:', len(candidates), '(count varies with files present)')
        for path in candidates:
            print('candidate:', path.relative_to(ROOT))
            try:
                compare(path, path.with_name('source-build-manifest.json'), expected)
            except (ValueError, OSError) as exc:
                print('comparison error:', exc)
    else:
        compare(Path(sys.argv[1]), Path(sys.argv[2]), expected)
    print('FAIL CLOSED: format research is not authorization or a baseline proof')
    return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError, IndexError) as exc:
        print('FAIL CLOSED:', exc, file=sys.stderr)
        sys.exit(1)
