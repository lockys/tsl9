#!/usr/bin/env python3
"""Read-only local receipt audit; deliberately never claims a passing proof."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'experiments/tsl9-feature-state-records/build/native-v1'
RECEIPT_SHA = '60ad17d54a1a916c82c3a8145d29eb79363db703709a350b4d4178b5757efc26'
EXPECTED_ARTIFACTS = {'compile.log', 'read.log', 'unit.d', 'unit.o'}
EXPECTED_DEPENDENCIES = sorted(['${CLANG_RESOURCE}/include/stdint.h', '${PROJECT_ROOT}/experiments/tsl9-feature-state-records/src/feature_state_records.v1.c'])
RECORDED_ROOT = 'C:/Users/locky/Documents/projects/tsl9-reversed/'
NDK = Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64')
RESOURCE = NDK / 'lib/clang/18'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def observe(path, expected=None):
    try:
        data = path.read_bytes()
    except OSError as exc:
        return {'path': str(path), 'status': 'missing' if not path.exists() else 'unreadable', 'error': str(exc), 'expected': expected}
    actual = {'bytes': len(data), 'sha256': digest(data)}
    return {'path': str(path), 'status': ('observed' if expected is None else 'match' if actual == expected else 'mismatch'), 'expected': expected, 'actual': actual}


def resolve_recorded(value):
    v = value.replace('\\', '/')
    mappings = [('${PROJECT_ROOT}/', ROOT), ('${CLANG_RESOURCE}/', RESOURCE), ('${LLVM_BIN}/', NDK / 'bin'), (RECORDED_ROOT, ROOT), (str(RESOURCE).replace('\\', '/') + '/', RESOURCE)]
    for prefix, root in mappings:
        if v.startswith(prefix):
            return root / v[len(prefix):], prefix
    return None, None


def dependency_listing(data):
    text = data.decode('utf-8').replace('\\\r\n', ' ').replace('\\\n', ' ')
    if not text.startswith('unit.o:'):
        raise ValueError('unexpected depfile target')
    # The recorded depfiles contain no escaped whitespace; reject it rather than misparse.
    tail = text[len('unit.o:'):]
    if '\\' in tail:
        raise ValueError('unsupported make escaping')
    return tail.split()


def audit(raw):
    receipt_match = digest(raw) == RECEIPT_SHA
    receipt = json.loads(raw)
    result = {'passed': False, 'receipt': {'path': str(BASE / 'measurement.json'), 'expected_sha256': RECEIPT_SHA, 'actual_sha256': digest(raw), 'status': 'match' if receipt_match else 'mismatch'}, 'inputs': {}, 'modes': {}, 'limitations': ['Local pin snapshot, not an external trust root; sequential reads do not prevent TOCTOU.', 'Recorded argv and exit codes are receipt claims, not OS trace; C compile flags unverified.', 'Dependency scope is exactly each current unit.d listing, not a complete historical compiler input closure.', 'No build scripts, compilers, target or hardware executed.']}
    for name, expected in receipt['inputs'].items():
        path, mapping = resolve_recorded(name)
        result['inputs'][name] = dict(observe(path, expected), mapping=mapping) if path else {'status': 'unmapped'}
    for mode in ('c', 'cpp'):
        entry = receipt['modes'][mode]
        artifact_keys = set(entry['artifacts'])
        artifacts = {name: observe(BASE / mode / name, entry['artifacts'][name]) if name in artifact_keys else {'status': 'unrecorded'} for name in sorted(EXPECTED_ARTIFACTS)}
        artifact_status = 'match' if artifact_keys == EXPECTED_ARTIFACTS and all(v['status'] == 'match' for v in artifacts.values()) else 'incomplete_or_mismatch'
        deps = []
        try:
            listed = dependency_listing((BASE / mode / 'unit.d').read_bytes())
            for name in listed:
                path, mapping = resolve_recorded(name)
                matches = [(key, val) for key, val in entry['dependencies'].items() if resolve_recorded(key)[0] == path] if path else []
                expected_sha = matches[0][1] if len(matches) == 1 else None
                obs = observe(path) if path else {'status': 'unmapped'}
                if path and obs['status'] == 'observed':
                    obs['status'] = 'match' if expected_sha and obs['actual']['sha256'] == expected_sha else 'mismatch' if expected_sha else 'unrecorded'
                deps.append({'listed': name, 'mapping': mapping, 'receipt_keys': [x[0] for x in matches], 'expected_sha256': expected_sha, **obs})
            expected_paths = sorted(str(resolve_recorded(name)[0]) for name in EXPECTED_DEPENDENCIES)
            recorded_paths = sorted(str(resolve_recorded(name)[0]) for name in entry['dependencies'])
            listed_paths = sorted(str(resolve_recorded(name)[0]) for name in listed)
            dep_status = 'match' if listed and recorded_paths == expected_paths and listed_paths == expected_paths and all(d['status'] == 'match' and len(d['receipt_keys']) == 1 for d in deps) else 'incomplete_or_mismatch'
        except (OSError, UnicodeError, ValueError) as exc:
            dep_status = 'missing_or_invalid: ' + str(exc)
        result['modes'][mode] = {'artifacts': artifacts, 'artifact_status': artifact_status, 'dependencies': deps, 'dependency_status': dep_status, 'recorded_compile_argv': entry['commands'][0]['argv'], 'recorded_compile_exit': entry['commands'][0]['exit']}
        if not entry['dependencies']:
            result['modes'][mode]['dependency_reason'] = 'empty recorded dependency set'
    curated = ROOT / 'experiments/tsl9-feature-state-records/src/feature_state_records.v1.c'
    formal = ROOT / 'src/native/receive/feature_state_records.c'
    a, b = observe(curated), observe(formal)
    result['source_comparison'] = {'curated': a, 'formal': b, 'status': ('equal' if a['actual']['sha256'] == b['actual']['sha256'] else 'drift') if 'actual' in a and 'actual' in b else 'missing_or_unreadable'}
    return result


def main():
    try:
        raw = (BASE / 'measurement.json').read_bytes()
        result = audit(raw)
        result['negative_controls'] = {'status': 'unavailable', 'scope': 'in-memory copies only; no file mutation'}
        try:
            if result['receipt']['status'] != 'match':
                raise ValueError('baseline receipt pin mismatch')
            original = json.loads(raw)
            old = original['modes']['c']['result']['passed']
            needle = b'"passed": true'
            if old is not True or raw.count(needle) != 2:
                raise ValueError('unexpected recorded passed field layout')
            altered_field = raw.replace(needle, b'"passed": false', 1)
            changed = json.loads(altered_field)
            if changed['modes']['c']['result']['passed'] is not False or changed['modes']['cpp']['result']['passed'] is not True:
                raise ValueError('mutation targeted wrong field')
            altered_byte = bytearray(raw)
            offset = raw.index(b'TSL9-original-FEATURE')
            before = altered_byte[offset]
            altered_byte[offset] ^= 1
            result['negative_controls'].update({'status': 'available', 'field': {'path': 'modes.c.result.passed', 'before': old, 'after': not old, 'pin_rejects': digest(altered_field) != RECEIPT_SHA}, 'byte': {'offset_zero_based': offset, 'before': before, 'after': altered_byte[offset], 'pin_rejects': digest(altered_byte) != RECEIPT_SHA}})
        except (ValueError, KeyError, TypeError) as exc:
            result['negative_controls']['reason'] = str(exc)
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({'passed': False, 'error': str(exc)}, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
