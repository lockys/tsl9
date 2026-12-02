#!/usr/bin/env python3
"""Fail-closed baseline staging; this does not implement the proposed generator."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
GUARD = ROOT / 'experiments/v4160-a968-data-spec-baseline/guard.py'
GUARD_PIN = '55feba686ccdb7f64ca4365697dc0294daa67a1118a34b5239668f8e91c6a8e8'


def load_guard():
    if hashlib.sha256(GUARD.read_bytes()).hexdigest() != GUARD_PIN:
        raise ValueError('baseline guard pin')
    spec = importlib.util.spec_from_file_location('baseline_guard', GUARD)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def stage(tree):
    """Copy the reference into a new tree, never altering the reference."""
    g = load_guard()
    source, build, data = g.load_inputs()
    g.compare_data(source, build, data)
    tree = Path(tree)
    if tree.exists():
        raise ValueError('tree already exists')
    for name in ('src', 'scripts', 'experiments', 'analysis'):
        root = g.REFERENCE / name
        for p in root.rglob('*'):
            if p.is_symlink():
                raise ValueError('snapshot symlink: ' + str(p))
        shutil.copytree(root, tree / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    for path in ('scripts/generate-source-build-manifest.py', 'scripts/verify-curated-source.py', 'src/source-manifest.json'):
        g.pinned((tree / path).read_bytes(), g.PINS[path], 'snapshot ' + path)
    for path, (raw, _) in data.items():
        dest = tree / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(raw)
    return g


def verify(tree, out):
    g = load_guard()
    source, build, data = g.load_inputs()
    g.compare_data(source, build, data)
    tree, out = Path(tree).resolve(), Path(out).resolve()
    for path in ('scripts/generate-source-build-manifest.py', 'scripts/verify-curated-source.py', 'src/source-manifest.json'):
        g.pinned((tree / path).read_bytes(), g.PINS[path], 'snapshot ' + path)
    for path, (raw, _) in data.items():
        g.need((tree / path).read_bytes() == raw, 'snapshot spec: ' + path)
    # Strictly reject duplicate keys/non-finite values in the pinned manifest.
    g.parse((tree / 'src/source-manifest.json').read_bytes(), 'snapshot manifest')
    cmd = [sys.executable] + (['-O'] if not __debug__ else []) + ['-B', str(tree / 'scripts/generate-source-build-manifest.py'), '--out', str(out)]
    result = subprocess.run(cmd, cwd=tree, capture_output=True, text=True)
    if result.returncode:
        raise ValueError('generator failed: ' + result.stderr.strip().splitlines()[-1])
    g.compare_generated(out.read_bytes(), (ROOT / 'src/source-build-manifest.json').read_bytes())
    summary = g.parse(result.stdout, 'generator summary')
    g.need(summary == {'passed': True, 'files': 173, 'code_units': 125, 'data_units': 13, 'sha256': g.PINS['src/source-build-manifest.json'], 'firmware_read': False}, 'generator summary')


def candidate(*_args):
    raise ValueError('candidate generator not implemented; fail closed')
