#!/usr/bin/env python3
"""Read-only comparison of residual audit's explicit input index (no payload output)."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / 'experiments/tsl9-APP-residual-access-audit'
sha = lambda data: hashlib.sha256(data).hexdigest()
index = json.loads((AUDIT / 'inputs-v1.json').read_bytes())
receipt = json.loads((AUDIT / 'verification-v1.json').read_bytes())
mismatches = []
for name, expected in index['reference_inputs'].items():
    path = ROOT / name
    actual = sha(path.read_bytes()) if path.is_file() else None
    if actual != expected:
        mismatches.append({'path': name, 'expected_sha256': expected, 'actual_sha256': actual})

def git_blob(revision):
    return subprocess.check_output(['git', '--no-replace-objects', 'show', revision + ':src/source-manifest.json'], cwd=ROOT, env={**__import__('os').environ, 'GIT_OPTIONAL_LOCKS': '0'})

print(json.dumps({
    'reference_count': len(index['reference_inputs']),
    'mismatches': mismatches,
    'receipt_index_matches': receipt['inputs_sha256'] == sha((AUDIT / 'inputs-v1.json').read_bytes()),
    'receipt_checker_matches': receipt['checker_sha256'] == sha((AUDIT / 'verify-v1.py').read_bytes()),
    'manifest_git_sha256': {rev: sha(git_blob(rev)) for rev in ('HEAD', 'd84eadd', '070d51b')},
}, indent=2))
