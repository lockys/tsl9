#!/usr/bin/env python3
"""Read-only local drift guard; local spec pins are not external approval."""
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
REFERENCE = ROOT / 'experiments/v4160-a968-source-path-integration/tree'
SPEC_PINS = '3614bf5e6281f0c6ed8bb8013aa2a44801ed7755e4dd45e7e021029be351ec40'
PINS = {
    'scripts/generate-source-build-manifest.py': '7c1fd60502256a51bd2807e5b95b0969dc801095765d04293815b5ffe25e52ae',
    'scripts/verify-curated-source.py': '1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832',
    'src/source-manifest.json': '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
    'src/source-build-manifest.json': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pairs(items):
    result = {}
    for k, v in items:
        need(k not in result, 'duplicate JSON key: ' + k)
        result[k] = v
    return result


def finite_float(value):
    number = float(value)
    need(math.isfinite(number), 'non-finite JSON number: ' + value)
    return number


def parse(raw, label):
    try:
        return json.loads(raw, object_pairs_hook=pairs, parse_float=finite_float, parse_constant=lambda x: (_ for _ in ()).throw(ValueError('non-finite JSON number: ' + x)))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ValueError('invalid JSON: ' + label) from e


def pinned(raw, expected, label):
    need(sha(raw) == expected, 'pin mismatch: ' + label)


def check_spec(raw, path, expected):
    obj = parse(raw, path)
    need(type(obj) is dict, 'spec object: ' + path)
    pinned(raw, expected, path)  # covers every field, type, value and order, not just flags
    need(type(obj.get('flags')) is dict and list(obj['flags']) == ['c', 'cpp'], 'spec flags modes: ' + path)
    for mode in ('c', 'cpp'):
        need(type(obj['flags'][mode]) is list and all(type(x) is str for x in obj['flags'][mode]), 'spec flags type: ' + path + ':' + mode)
    return obj


def load_inputs(root=ROOT):
    raw_pins = (HERE / 'local-observed-pins.json').read_bytes()
    pinned(raw_pins, SPEC_PINS, 'local observed pins')
    specs = parse(raw_pins, 'local observed pins')
    records = {}
    for path, pin in PINS.items():
        raw = (root / path).read_bytes()
        pinned(raw, pin, path)
        if path.endswith('.json'):
            records[path] = parse(raw, path)
    manifest = records['src/source-manifest.json']
    units = manifest['native_data_units']
    paths = [u['spec'] for u in units]
    need(len(paths) == 13 and len(set(paths)) == 13 and list(specs) == paths, 'spec inventory/order')
    data = {}
    for path in paths:
        p = Path(path)
        need(not p.is_absolute() and '..' not in p.parts and path.startswith('experiments/'), 'spec path: ' + path)
        f = root / p
        need(f.resolve().is_relative_to((root / 'experiments').resolve()), 'spec path escape: ' + path)
        raw = f.read_bytes()
        data[path] = (raw, check_spec(raw, path, specs[path]))
    return manifest, records['src/source-build-manifest.json'], data


def compare_data(manifest, fixed, data):
    units, profiles = [], {}
    for unit in manifest['native_data_units']:
        flags = data[unit['spec']][1]['flags']
        profile = sha(json.dumps(flags, sort_keys=True, separators=(',', ':')).encode())
        profiles[profile] = flags
        units.append({k: unit[k] for k in ('name', 'curated_unit') } | {'profile': profile})
    need(fixed['native_data_units'] == units, 'fixed data units/order')
    need(fixed['data_profiles'] == profiles, 'fixed data profiles/flags')
    profile = next(u['profile'] for u in units if u['name'] == 'input-counter-data')
    for key, name, path in [('window', 'conditional-window-1ab37', 'src/native/receive/conditional_window_1ab37.c'), ('opaque', 'opaque-allowed-gaps', 'src/native/receive/opaque_allowed_gaps.c')]:
        need(fixed[key] == {'name': name, 'curated_unit': path, 'profile': profile}, 'fixed ' + key)


def compare_generated(generated, expected):
    parse(generated, 'generated manifest')
    need(generated == expected, 'generated manifest differs from fixed manifest')


def run(root=ROOT, reference=REFERENCE, generated_transform=None):
    manifest, fixed, data = load_inputs(root)
    compare_data(manifest, fixed, data)
    # The old isolated source tree contains the generator's other dependencies.
    # Reject symlinks before copying; never write to the repository.
    with tempfile.TemporaryDirectory(prefix='a968-spec-baseline-') as temp:
        tree = Path(temp) / 'tree'
        for name in ('src', 'scripts', 'experiments', 'analysis'):
            source = reference / name
            for p in source.rglob('*'):
                need(not p.is_symlink(), 'snapshot symlink: ' + str(p))
            shutil.copytree(source, tree / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        for path in ('scripts/generate-source-build-manifest.py', 'scripts/verify-curated-source.py', 'src/source-manifest.json'):
            pinned((tree / path).read_bytes(), PINS[path], 'snapshot ' + path)
        for path, (raw, _) in data.items():
            dest = tree / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
        out = Path(temp) / 'generated.json'
        cmd = [sys.executable] + (['-O'] if not __debug__ else []) + ['-B', str(tree / 'scripts/generate-source-build-manifest.py'), '--out', str(out)]
        result = subprocess.run(cmd, cwd=tree, capture_output=True, text=True)
        need(result.returncode == 0, 'generator failed: ' + result.stderr.strip())
        generated = out.read_bytes()
        if generated_transform is not None:
            generated = generated_transform(generated)
        compare_generated(generated, (root / 'src/source-build-manifest.json').read_bytes())
        summary = parse(result.stdout, 'generator summary')
        need(summary == {'passed': True, 'files': 173, 'code_units': 125, 'data_units': 13, 'sha256': PINS['src/source-build-manifest.json'], 'firmware_read': False}, 'generator summary')
    print('PASS: fixed manifest and 13 locally observed specs; external spec approval NOT established')


if __name__ == '__main__':
    try:
        run()
    except (ValueError, OSError, KeyError, TypeError, StopIteration) as exc:
        print('FAIL: ' + str(exc), file=sys.stderr)
        sys.exit(1)
