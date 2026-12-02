import hashlib
import json
import subprocess
import sys
import check


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def rejects(fn):
    try:
        fn()
    except ValueError:
        return
    raise RuntimeError('mutation accepted')


data = check.BIN.read_bytes()
result = check.guard(data)
require(result['requested_case']['a1'] == '0x2000c1f4', 'case')
require(result['tail']['ra'] == 'unchanged by decoded window', 'tail')
# Flip every bit of every actual instruction, including every operand field.
# Decode directly so the full-image digest cannot mask an ineffective decoder.
for byte in range(len(check.WINDOW)):
    for bit in range(8):
        changed = bytearray(check.WINDOW)
        changed[byte] ^= 1 << bit
        rejects(lambda: check.decode(changed))
        altered = bytearray(data)
        altered[0x82a8 - check.BASE + byte] ^= 1 << bit
        rejects(lambda: check.guard(altered))
rejects(lambda: check.guard(data[:-1]))
changed = bytearray(data)
changed[-1] ^= 1
rejects(lambda: check.guard(changed))
for opt in ([], ['-O']):
    p = subprocess.run([sys.executable, '-B', *opt, str(check.Path(check.__file__))],
                       capture_output=True, text=True, check=False)
    obj = json.loads(p.stdout)
    require(p.returncode == 1 and obj['passed'] is False and obj['overall'] is False, 'CLI false and exit 1')
    require(obj['pre_sha256'] == obj['post_sha256'] == check.SHA, 'pre/post')
require(hashlib.sha256(check.BIN.read_bytes()).hexdigest() == check.SHA, 'post-test digest')
print('ok: full pin, all instruction bits mutated, CLI normal/-O')
