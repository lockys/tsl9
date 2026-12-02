#!/usr/bin/env python3
"""Recompile the source aggregate and run the ET_REL observer twice, offline."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
OBSERVER = ROOT / 'experiments/v4160-symbolic-direct-full-next/fresh_aggregate_tx_probe_v2.py'
BUILD = ROOT / 'scripts/verify-source-aggregate.py'
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
NEGATIVES = ['incoming ordinal', 'incoming addend', 'retained relocation removed',
             'wrong RAM reference', 'missing RAM', 'missing TX', 'duplicate RAM', 'duplicate TX']


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-dir', required=True, type=Path)
    args = parser.parse_args()
    tools = args.tool_dir.resolve()
    work = Path(tempfile.mkdtemp(prefix='v4160-fresh-source-tx-')).resolve()
    print('Evidence directory: ' + str(work), flush=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    baseline = work / 'baseline'  # verify-source-aggregate requires a nonexistent path
    commands = [
        ('build', [sys.executable, '-B', str(BUILD), '--tool-dir', str(tools), '--out', str(baseline), '--compact-map']),
        ('normal', [sys.executable, '-B', str(OBSERVER), '--baseline', str(baseline), '--tool-dir', str(tools)]),
        ('optimized', [sys.executable, '-B', '-O', str(OBSERVER), '--baseline', str(baseline), '--tool-dir', str(tools)]),
    ]
    identity = {str(p): digest(p) for p in [BIN, ROOT / 'src/source-build-manifest.json',
                ROOT / 'src/compact-layout.json', BUILD, OBSERVER,
                *[tools / (n + '.exe') for n in ('clang', 'ld.lld', 'llvm-objcopy')]]}
    (work / 'identity.json').write_text(json.dumps(identity, indent=2), encoding='utf-8')
    reports = {}
    for name, command in commands:
        p = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True)
        (work / (name + '.stdout.json')).write_text(p.stdout, encoding='utf-8')
        (work / (name + '.stderr.txt')).write_text(p.stderr, encoding='utf-8')
        (work / (name + '.command.json')).write_text(json.dumps({'argv': command, 'exit': p.returncode}, indent=2), encoding='utf-8')
        expected_exit = 0 if name == 'build' else 1
        if p.returncode != expected_exit:
            raise ValueError(name + ' unexpected exit: ' + str(p.returncode))
        reports[name] = json.loads(p.stdout)
        if name == 'build' and reports[name].get('passed') is not True:
            raise ValueError('aggregate verification failed')
    for name in ('normal', 'optimized'):
        report = reports[name]
        if report.get('status') != 'FRESH_AGGREGATE_ET_REL_OBSERVER_ONLY' or report.get('passed') is not False:
            raise ValueError(name + ' observer incomplete or unexpected status')
        for mode in ('c', 'cpp'):
            case = report['cases'][mode]
            obs = case['placed_observation']  # historical field name; still unplaced ET_REL
            if not all(obs['comparison'].values()):
                raise ValueError(name + ' ' + mode + ' comparison differs')
            if any(obs[label]['negatives'] != NEGATIVES for label in ('baseline', 'candidate')):
                raise ValueError(name + ' ' + mode + ' negative controls incomplete')
            for key in ('baseline_relink_exact', 'alias_baseline_relink_exact', 'omitted_alias_detected',
                        'wrong_alias_detected', 'missing_leaf_detected', 'wrong_predicate_detected'):
                if case[key] is not True:
                    raise ValueError(name + ' ' + mode + ' failed: ' + key)
    if reports['normal'] != reports['optimized']:
        raise ValueError('normal and optimized reports differ')
    print('Completed: fresh C/C++ aggregates and identical normal/-O ET_REL observations; not flashable.')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print('Incomplete: ' + str(exc), file=sys.stderr)
        sys.exit(1)
