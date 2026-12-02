import sys
if not sys.flags.isolated:
    sys.stderr.write('requires Python -I\n')
    raise SystemExit(2)
sys.dont_write_bytecode = True
import ast
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

proof = Path(__file__).with_name('proof.py')
for optimize in (False, True):
    cmd = [sys.executable, '-I', '-B'] + (['-O'] if optimize else []) + [str(proof)]
    run = subprocess.run(cmd, capture_output=True, text=True)
    result = json.loads(run.stdout)
    if run.returncode != 1 or result['passed'] is not False or result['local_guard_semantics'] is not False or result['error'] is not None or not result['pinned'] or not result['unchanged'] or not result['checks'] or not all(result['checks'].values()):
        raise SystemExit('proof failed: ' + repr(result))
    bad = subprocess.run(cmd + ['unexpected'], capture_output=True, text=True)
    if bad.returncode != 1 or json.loads(bad.stdout)['error'] is None:
        raise SystemExit('argument rejection failed')
# Run the real CLI against an isolated copy with malformed input: the actual
# read and final snapshot must still be reported when semantic checks raise.
root = proof.resolve().parents[2]
tree = ast.parse(proof.read_text(encoding='utf-8'))
pins = ast.literal_eval(next(n.value for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'PINS' for t in n.targets)))
with tempfile.TemporaryDirectory() as tmp:
    copy_root = Path(tmp)
    copy_proof = copy_root / proof.resolve().relative_to(root)
    copy_proof.parent.mkdir(parents=True)
    shutil.copyfile(proof, copy_proof)
    for path in pins:
        dst = copy_root / path
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / path, dst)
    (copy_root / 'src/source-manifest.json').write_text('{', encoding='utf-8')
    for flags in (['-I', '-B'], ['-I', '-O', '-B']):
        run = subprocess.run([sys.executable, *flags, str(copy_proof)], capture_output=True, text=True)
        result = json.loads(run.stdout)
        if (run.returncode != 1 or result['passed'] is not False or result['local_guard_semantics'] is not False
                or not result['error'] or result['pinned'] or not result['unchanged']
                or result['checks'].get('actual_read_matches_snapshot') is not True
                or result['actual'] != result['after']):
            raise SystemExit('failure snapshot reporting failed: ' + repr(result))
plain = subprocess.run([sys.executable, '-B', str(proof)], capture_output=True, text=True)
if plain.returncode != 2 or plain.stdout:
    raise SystemExit('isolation guard failed')
print('normal, -O, argument rejection, and early isolation guard passed')
