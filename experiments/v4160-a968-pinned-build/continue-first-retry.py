#!/usr/bin/env python3
"""Historical continuation, disabled to protect the recorded run."""
raise SystemExit('continue-first-retry disabled: would modify an existing run')
import hashlib, json, subprocess
from pathlib import Path
w = Path(__file__).resolve().parent / 'run-01'
t = w / 'tree'
m = t / 'src/compact-layout.json'
new = hashlib.sha256(m.read_bytes()).hexdigest()
old = 'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b'
assert json.loads(m.read_text())['selected_prelink_sha256'] == 'e3df31f5172384730127d87cf6c613f511c3f534c27ddbbe83b7c781edf7e9b9'
for name in ('build-compact-source-layout.py', 'verify-source-aggregate.py'):
 p = t / 'scripts' / name
 b = p.read_bytes(); assert b.count(old.encode()) == 1
 p.write_bytes(b.replace(old.encode(), new.encode()))
cmd = json.loads((w / 'attempt.json').read_text())['command']
cmd[cmd.index('--out') + 1] = str(w / 'retry-output-2')
r = subprocess.run(cmd, cwd=t, capture_output=True, text=True)
(w / 'retry-2.json').write_text(json.dumps(dict(command=cmd, returncode=r.returncode, stdout=r.stdout, stderr=r.stderr, mapping_sha256=new), indent=2), encoding='utf-8')
print(r.stderr, 'returncode:', r.returncode)
