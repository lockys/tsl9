#!/usr/bin/env python3
"""Fresh compact baseline and hash-guarded replay, entirely offline."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

if not __debug__:
    sys.exit('Do not use python -O')
ROOT = Path(__file__).resolve().parents[2]
p = argparse.ArgumentParser()
p.add_argument('--tool-dir', type=Path, required=True)
p.add_argument('--spans-baseline', type=Path, help='Optional build-source-spans output directory')
a = p.parse_args()
tools = a.tool_dir.resolve()
proof = runpy.run_path(str(ROOT / 'experiments/callback-scheduler-original-link/check.py'))
for name in ('clang.exe', 'ld.lld.exe'):
    proof['sched'].checked(tools / name, name)

def run(command):
    result = subprocess.run([str(x) for x in command], capture_output=True, text=True)
    if result.returncode:
        raise ValueError(result.stdout + result.stderr)
    return result.stdout

def hashes(base):
    return {mode: hashlib.sha256((base / 'source' / ('NOT-FLASHABLE-unplaced-' + mode + '.o')).read_bytes()).hexdigest()
            for mode in ('c', 'cpp')}

with tempfile.TemporaryDirectory(prefix='isolated-aggregate-replay-') as tmp:
    base = Path(tmp) / 'compact'
    build = run([sys.executable, '-B', ROOT / 'scripts/build-compact-source-layout.py', '--tool-dir', tools, '--out', base])
    if not json.loads(build)['passed']:
        raise ValueError('Compact build failed')
    before = hashes(base)
    replay_cmd = [sys.executable, '-B', ROOT / 'experiments/callback-scheduler-original-link/replay.py',
                  '--base', base, '--tool-dir', tools, '--baseline-sha256-c', before['c'],
                  '--baseline-sha256-cpp', before['cpp']]
    if a.spans_baseline is not None:
        replay_cmd.extend(['--spans-baseline', a.spans_baseline.resolve()])
    replay = run(replay_cmd)
    after = hashes(base)
    if before != after:
        raise ValueError('Baseline aggregate changed during replay')
    print(json.dumps({'passed': True, 'baseline_sha256_before': before, 'baseline_sha256_after': after,
                      'baseline_mutation_rejected': True, 'replay_output': replay,
                      'hardware_validated': False}, indent=2))
