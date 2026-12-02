#!/usr/bin/env python3
"""Fail-closed manifest integration draft. Never executes target code."""
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / 'experiments/v4160-a968-source-path-integration/tree'
PINS = {
    'scripts/generate-source-build-manifest.py': '7c1fd60502256a51bd2807e5b95b0969dc801095765d04293815b5ffe25e52ae',
    'scripts/verify-curated-source.py': '1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832',
    'src/source-manifest.json': '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
    'experiments/v4160-a968-derived-provenance/prototype.py': 'b7ef175f182f5438397d97e107e2473d912056b0ab0942bba2adec79fc71ffec',
    'experiments/v4160-a968-pic-split/leaf.c': '9011f780da9a96f71e486a46bfa89e0f92f3f93e2197c21d92a5760ccbb58200',
}
DERIVED = '2ea63e56b3cccebd592f2786a927876ee17b4e650de429f7b8a0d6bf6a0467f6'
SOURCE = 'src/native/receive/state_leaf_reads.c'
LEAF = 'src/native/receive/state_leaf_a968_pic.c'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inventory(path):
    result = {}
    for p in path.rglob('*'):
        require(not p.is_symlink(), 'alias/symlink: ' + str(p))
        if p.is_file():
            result[p.relative_to(path).as_posix()] = digest(p)
    return result


def prepare(tree, pin_root=ROOT):
    for path, pin in PINS.items():
        require(digest(pin_root / path) == pin, 'input pin: ' + path)
    # Copy the isolated dependency snapshot, but require the entire source snapshot
    # to match the current repository, not just the target unit.
    require(inventory(REFERENCE / 'src') == inventory(ROOT / 'src'), 'source baseline differs')
    for name in ('src', 'scripts', 'experiments', 'analysis'):
        inventory(REFERENCE / name)  # reject aliases before copytree follows them
        shutil.copytree(REFERENCE / name, tree / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    for path in ('scripts/generate-source-build-manifest.py', 'scripts/verify-curated-source.py', 'src/source-manifest.json'):
        require(digest(tree / path) == PINS[path], 'snapshot pin: ' + path)
    manifest = json.loads((tree / 'src/source-manifest.json').read_bytes())
    for unit in manifest['native_data_units']:
        rel = Path(unit['spec'])
        source = ROOT / rel
        require(not rel.is_absolute() and '..' not in rel.parts and source.resolve().is_relative_to(ROOT / 'experiments'), 'bounded data spec')
        dest = tree / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)


def generator(tree, output):
    return subprocess.run([sys.executable, *(['-O'] if not __debug__ else []), '-B', str(tree / 'scripts/generate-source-build-manifest.py'), '--out', str(output)],
                          cwd=tree, text=True, capture_output=True)


def check_baseline(tree, output, result):
    require(result.returncode == 0, 'baseline generator failed: ' + result.stderr)
    summary = json.loads(result.stdout)
    record = json.loads(output.read_bytes())
    manifest = json.loads((tree / 'src/source-manifest.json').read_bytes())
    verifier = runpy.run_path(str(tree / 'scripts/verify-curated-source.py'))
    require(summary == {'passed': True, 'files': 173, 'code_units': 125, 'data_units': 13,
                        'sha256': digest(output), 'firmware_read': False}, 'baseline summary')
    require(record['schema'] == 'tsl9-source-build-v1', 'baseline schema')
    require(len(record['files']) == 173 and len(record['native_units']) == 125 and
            len(record['native_data_units']) == 13, 'baseline inventory')
    require(record['files'] == [{k: x[k] for k in ('destination', 'sha256')} for x in manifest['files']], 'baseline files')
    require(record['native_units'] == [{k: x[k] for k in ('name', 'curated_unit', 'profile')} for x in manifest['native_units']], 'baseline units')
    for unit in manifest['native_units']:
        require(record['code_profiles'][unit['profile']] == {mode: verifier['flags'](unit, mode) for mode in ('c', 'cpp')}, 'baseline profile')
    require(set(record['code_profiles']) == {u['profile'] for u in manifest['native_units']}, 'baseline profile inventory')
    data = []
    profiles = {}
    for unit in manifest['native_data_units']:
        flags = json.loads((tree / unit['spec']).read_bytes())['flags']
        pin = hashlib.sha256(json.dumps(flags, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        profiles[pin] = flags
        data.append({'name': unit['name'], 'curated_unit': unit['curated_unit'], 'profile': pin})
    require(record['native_data_units'] == data and record['data_profiles'] == profiles, 'baseline data')
    profile = next(x['profile'] for x in data if x['name'] == 'input-counter-data')
    for key, name in (('window', 'conditional-window-1ab37'), ('opaque', 'opaque-allowed-gaps')):
        path = 'src/native/receive/' + ('conditional_window_1ab37.c' if key == 'window' else 'opaque_allowed_gaps.c')
        require(record[key] == {'name': name, 'curated_unit': path, 'profile': profile}, 'baseline ' + key)
    require(set(record) == {'schema', 'files', 'native_units', 'code_profiles', 'native_data_units', 'data_profiles', 'window', 'opaque'}, 'baseline fields')


def rejected(result, output, message):
    require(result.returncode == 1, 'unexpected generator exit')
    require(result.stderr.splitlines()[-1:] == ['ValueError: ' + message], 'unexpected generator rejection')
    require(not output.exists(), 'unexpected generator artifact')


def stage(tree):
    proto = runpy.run_path(str(ROOT / 'experiments/v4160-a968-derived-provenance/prototype.py'))
    original = (tree / SOURCE).read_bytes()
    origin = (tree / proto['ORIGIN']).read_bytes()
    require(original == origin, 'origin/curated baseline mismatch')
    derived = proto['derive'](original)
    require(hashlib.sha256(derived).hexdigest() == DERIVED, 'derived source pin')
    (tree / SOURCE).write_bytes(derived)
    (tree / LEAF).write_bytes((ROOT / 'experiments/v4160-a968-pic-split/leaf.c').read_bytes())


def main():
    with tempfile.TemporaryDirectory(prefix='a968-manifest-draft-') as tmp:
        tmp = Path(tmp)
        tree = tmp / 'tree'
        prepare(tree)
        base = generator(tree, tmp / 'baseline.json')
        check_baseline(tree, tmp / 'baseline.json', base)
        # Test the actual generator with the exact staged derived and PIC sources.
        stage(tree)
        result = generator(tree, tmp / 'candidate.json')
        print(json.dumps({'baseline_generator_exit': base.returncode,
                          'candidate_generator_exit': result.returncode,
                          'candidate_stderr': result.stderr,
                          'candidate_manifest_exists': (tmp / 'candidate.json').exists(),
                          'status': 'INCOMPLETE: no independently approved exact manifest delta; no acceptance',
                          'target_execution': False}, indent=2))
        rejected(result, tmp / 'candidate.json', 'Complete curated C/C++ inventory')
    # The wrapper must itself be nonzero: a demonstrated rejection is not integration.
    return 2


if __name__ == '__main__':
    sys.exit(main())
