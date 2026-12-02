"""Read-only checks of the existing isolated fresh evidence; not an aggregate gate."""
import copy
import hashlib
import json
import pathlib
import runpy
import subprocess
import sys
import tempfile

root = pathlib.Path(tempfile.gettempdir()) / 'tsl9-residual-isolated-jmcwxtm0'
llvm = pathlib.Path.home() / 'AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'
base = root / 'build/curated-source/NEW-ISOLATED-RECEIPT-NOT-HISTORICAL'
code = runpy.run_path(str(root / 'scripts/verify-curated-source.py'))
record = json.loads((base / 'verification.json').read_bytes())
manifest = code['metadata']()
assert code['audit'](base, record, manifest) == record['results']
bad = copy.deepcopy(record)
bad['inputs'][next(iter(bad['inputs']))] = '0' * 64
try:
    code['audit'](base, bad, manifest)
except ValueError as e:
    assert 'Owned build and exact unchanged inputs' in str(e)
else:
    raise AssertionError('modified input pin accepted')
summary = json.loads((pathlib.Path(__file__).parent / 'receipt.json').read_bytes())
assert summary['complete'] and len(summary['rows']) == 8
for row in summary['rows']:
    receipt = pathlib.Path(row['fresh_receipt'])
    assert hashlib.sha256(receipt.read_bytes()).hexdigest() == row['receipt_sha256']
    cmd = [sys.executable, row['command'][1], '--tool-dir', str(llvm), '--replay', str(receipt.parent)]
    p = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
    assert p.returncode == 0, (row['unit'], p.stdout, p.stderr)
# The CODE receipt is pinned byte-for-byte, not an interchangeable pointer.
config = json.loads((root / 'experiments/tsl9-safe-gap-functions/source-proof-v1.json').read_bytes())
key = config['curation']
assert hashlib.sha256((root / key).read_bytes()).hexdigest() == config['pins'][key]
assert hashlib.sha256((base / 'verification.json').read_bytes()).hexdigest() != config['pins'][key]
print(json.dumps({'code_fresh_replay': True, 'modified_input_rejected': True, 'data_fresh_replays': 8, 'fresh_code_rejected_by_existing_pin': True, 'original_aggregate_passed': False}))
