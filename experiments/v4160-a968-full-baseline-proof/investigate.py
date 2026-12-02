#!/usr/bin/env python3
"""Fail-closed investigation, not a baseline attestation."""
import hashlib
import json
import os
from pathlib import Path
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
    'src/source-build-manifest.json': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
    'analysis/v4160-irq-native-2026-10-21/compiler-review/elf32.py': '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141',
}
SPEC_PIN = '3614bf5e6281f0c6ed8bb8013aa2a44801ed7755e4dd45e7e021029be351ec40'


def check(raw, pin, name):
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError('pin mismatch: ' + name)


def run(tool_dir):
    # Never permit this preliminary investigation to certify a baseline.
    pin_file = ROOT / 'experiments/v4160-a968-data-spec-baseline/local-observed-pins.json'
    raw = pin_file.read_bytes()
    check(raw, SPEC_PIN, 'local spec pins')
    specs = json.loads(raw)
    with tempfile.TemporaryDirectory(prefix='a968-full-investigation-') as tmp:
        tree = Path(tmp) / 'tree'
        for name in ('src', 'scripts', 'experiments', 'analysis'):
            for path in (REFERENCE / name).rglob('*'):
                if path.is_symlink():
                    raise ValueError('snapshot symlink: ' + str(path))
            shutil.copytree(REFERENCE / name, tree / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        # Fixed manifest comes from the earlier pinned local source, not dirty src.
        for path, pin in PINS.items():
            source = ROOT / path if path == 'src/source-build-manifest.json' else tree / path
            raw = source.read_bytes()
            check(raw, pin, path)
            if path == 'src/source-build-manifest.json':
                (tree / path).write_bytes(raw)
        for path, pin in specs.items():
            rel = Path(path)
            if rel.is_absolute() or '..' in rel.parts or not path.startswith('experiments/'):
                raise ValueError('unsafe spec path: ' + path)
            raw = (ROOT / rel).read_bytes()
            check(raw, pin, path)
            dest = tree / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
        py = [sys.executable] + (['-O'] if not __debug__ else []) + ['-B']
        generated = Path(tmp) / 'generated.json'
        gen = subprocess.run(py + [str(tree / 'scripts/generate-source-build-manifest.py'), '--out', str(generated)], cwd=tree, capture_output=True, text=True)
        print('generator exit:', gen.returncode, flush=True)
        print(gen.stdout, gen.stderr, flush=True)
        if gen.returncode or not generated.exists() or generated.read_bytes() != (tree / 'src/source-build-manifest.json').read_bytes():
            raise ValueError('generator output not fixed manifest')
        command = py + [str(tree / 'scripts/verify-curated-source.py'), '--tool-dir', str(Path(tool_dir).resolve()), '--build-root', str(tree / 'build/curated-source/investigation')]
        print('running full verifier (500 compile jobs followed by audit)', flush=True)
        result = subprocess.run(command, cwd=tree, capture_output=True, text=True)
        print('verifier exit:', result.returncode, flush=True)
        print(result.stdout, result.stderr, flush=True)
        if result.returncode:
            for log in (tree / 'build/curated-source/investigation').rglob('compile.log'):
                if log.stat().st_size:
                    print('compile log:', log.relative_to(tree), flush=True)
                    print(log.read_text(errors='replace'), flush=True)
            raise ValueError('full verifier failed; no baseline')
        # Remaining receipt, all-dependency pinning and mutation tests are not implemented.
        raise ValueError('full verifier succeeded but baseline trust and mutation tests are not implemented')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('usage: investigate.py LLVM_BIN_DIR')
    try:
        run(sys.argv[1])
    except (OSError, ValueError, KeyError) as exc:
        print('FAIL CLOSED:', exc, file=sys.stderr)
        sys.exit(1)
