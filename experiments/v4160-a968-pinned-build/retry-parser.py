#!/usr/bin/env python3
raise SystemExit('retry-parser disabled: would modify an existing run')
import json, subprocess
from pathlib import Path
w = Path(__file__).resolve().parent / 'run-01'
cmd = json.loads((w / 'attempt.json').read_text())['command']
cmd[cmd.index('--out') + 1] = str(w / 'retry-output-3')
r = subprocess.run(cmd, cwd=w / 'tree', capture_output=True, text=True)
(w / 'retry-3.json').write_text(json.dumps(dict(command=cmd, returncode=r.returncode, stdout=r.stdout, stderr=r.stderr), indent=2), encoding='utf-8')
print(r.stderr, 'returncode:', r.returncode)
