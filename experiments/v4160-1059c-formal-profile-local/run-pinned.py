#!/usr/bin/env python3
"""Pin the verifier before and after running it; never execute target code."""
import hashlib
import subprocess
import sys
from pathlib import Path

path = Path(__file__).resolve().with_name('verify.py')
pin = '3a490c69a204e704704e08bbfe5500147c35b6c7197943581a9586876f8554e8'
def checked():
    if hashlib.sha256(path.read_bytes()).hexdigest() != pin:
        raise ValueError('verifier identity changed')
try:
    checked()
    print('verifier sha256', pin, flush=True)
    result = subprocess.run([sys.executable, '-B', *(['-O'] if sys.flags.optimize else []), str(path)], check=False)
    checked()
    sys.exit(result.returncode)
except Exception as error:
    print('pin failure:', error, file=sys.stderr)
    sys.exit(1)
