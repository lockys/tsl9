import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

SCRIPT = Path(__file__).with_name('survey.py')
spec = importlib.util.spec_from_file_location('survey', SCRIPT)
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)

def check(ok, message):
    if not ok:
        raise RuntimeError(message)

def rejects(fn, message):
    try:
        fn()
    except ValueError as exc:
        check(str(exc) == message, 'wrong rejection: ' + str(exc))
    else:
        raise RuntimeError('mutation accepted')

def tests():
    data = s.BIN.read_bytes()
    report = s.survey(data)
    check(len(report['instructions']) == 9 and len(report['memory']) == 3, 'counts')
    # Mutate actual encoded operand bits in each access; decode first, not hash-only.
    for pc, direction, width, base, reg, immediate in s.EXPECTED_MEMORY:
        for bit, field in ((15, 3), (7 if direction == 'read' else 20, 4),
                           (20 if direction == 'read' else 7, 5)):
            changed = bytearray(data)
            offset = pc - s.BASE
            word = int.from_bytes(changed[offset:offset+4], 'little') ^ (1 << bit)
            changed[offset:offset+4] = word.to_bytes(4, 'little')
            altered = s.memory(s.walk(changed, s.START, s.END, s.BASE))
            original = next(x for x in s.EXPECTED_MEMORY if x[0] == pc)
            actual = next(x for x in altered if x[0] == pc)
            check(actual[field] != original[field], 'operand mutation did not decode')
            check(all(actual[k] == original[k] for k in range(6) if k != field), 'unexpected operand change')
            rejects(lambda: s.survey(changed), 'instruction ledger mismatch')
    # Change a decodable operand in every remaining target instruction.
    for pc, bit in ((0x14668, 2), (0x1466a, 2), (0x1466c, 2),
                    (0x1466e, 2), (0x14670, 2), (0x14676, 7)):
        changed = bytearray(data)
        changed[pc - s.BASE + bit // 8] ^= 1 << (bit % 8)
        rejects(lambda: s.survey(changed), 'instruction ledger mismatch')
    # Unsupported encodings in the actual window fail at decoding, not the ledger.
    for pc, replacement, message in ((s.START, b'\x00\x00', 'reserved addi4spn'),
                                     (s.START, b'\xff\xff', 'long or truncated')):
        changed = bytearray(data)
        changed[pc - s.BASE:pc - s.BASE + 2] = replacement
        rejects(lambda: s.survey(changed), message)
    # A valid conditional branch is decoded and explicitly classified as no memory.
    branch = bytes.fromhex('63000000')  # beq x0,x0,0
    listing = s.walk(branch, 0, 4, 0)
    check(listing == ((0,0x63,4,'beq',None,0,0,0),) and s.memory(listing) == (), 'branch')
    for blob, message in ((b'\xff\xff', 'long or truncated'), (b'\x03\x00', 'long or truncated'),
                          (b'\x00\x00', 'reserved addi4spn')):
        rejects(lambda: s.walk(blob, 0, len(blob), 0), message)
    original = Path.read_bytes
    for target, post in ((s.BIN, 3), (s.SOURCE, 2)):
        for mode in ('changed', 'missing', 'pre_changed', 'pre_missing'):
            count = [0]
            def read(path):
                if path == target:
                    count[0] += 1
                    if (mode == 'missing' and count[0] == post) or (mode == 'pre_missing' and count[0] == 1):
                        raise OSError('secret path')
                    value = original(path)
                    if (mode == 'changed' and count[0] == post) or (mode == 'pre_changed' and count[0] == 1):
                        return value + b'x'
                    return value
                return original(path)
            output = io.StringIO()
            with patch.object(Path, 'read_bytes', read), contextlib.redirect_stdout(output):
                code = s.main()
            r = json.loads(output.getvalue())
            check(code == 1 and r == {'bounded_passed': False, 'passed': False, 'error': 'input or verification failure'}, 'posthash leak')
            check(count[0] >= 2, 'posthash skipped')

if '--inner' in sys.argv:
    tests()
else:
    for flag in ([], ['-O']):
        p = subprocess.run([sys.executable, '-B', *flag, str(SCRIPT)], capture_output=True, text=True)
        check(p.returncode == 1, 'exit')
        r = json.loads(p.stdout)
        check(r['passed'] is False and r['bounded_passed'] is True, 'report')
        check(r['bin_sha256_before'] == r['bin_sha256_after'] == s.PIN and
              r['source_sha256_before'] == r['source_sha256_after'] == s.SOURCE_PIN, 'hash report')
        p = subprocess.run([sys.executable, '-B', *flag, __file__, '--inner'], capture_output=True, text=True)
        check(p.returncode == 0, p.stderr)
    print('normal and -O: passed')
