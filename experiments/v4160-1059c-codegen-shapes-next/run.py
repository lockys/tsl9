import hashlib, subprocess, sys, uuid
from pathlib import Path
here = Path(__file__).resolve().parent
verify = here/'verify.py'
pin = '57973b6dc99e54280a53745d21aa5c4d9562e494d33573fbea0542847a4cc108'
def check():
    if hashlib.sha256(verify.read_bytes()).hexdigest() != pin:
        raise ValueError('verifier identity')
check()
out = here/('verification-'+uuid.uuid4().hex+('-optimized' if sys.flags.optimize else '-normal')+'.txt')
with out.open('x', encoding='utf-8') as log:
    p = subprocess.run([sys.executable, '-B', *(['-O'] if sys.flags.optimize else []), str(verify)], stdout=log, stderr=subprocess.STDOUT)
check()
print(out, 'exit', p.returncode)
sys.exit(p.returncode)
