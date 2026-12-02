import json
import subprocess
import sys
import unittest
from unittest.mock import patch

import verify


class VerificationTests(unittest.TestCase):
    def test_cli(self):
        for args in ([], ['--force'], ['--force-false'], ['--unknown'], ['--force', '--unknown']):
            proc = subprocess.run([sys.executable, *(['-O'] if sys.flags.optimize else []),
                                   str(verify.HERE / 'verify.py'), *args],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1)
            result = json.loads(proc.stdout)
            self.assertIs(result['passed'], False)
            self.assertNotIn('PASS', proc.stdout)
            if not args or args == ['--force']:
                self.assertTrue(result['static_checks_passed'], result)

    def test_source_mutations_direct(self):
        source = verify.SOURCE.read_bytes()
        verify.check_source(source)
        for old, new in [(b'slli a5, a0, 18', b'slli a5, a0, 19'),
                         (b'c.and a0, a4', b'c.or a0, a4')]:
            with self.assertRaises(ValueError):
                verify.check_source(source.replace(old, new, 1))

    def test_finally_checks_every_input_on_exception_and_drift(self):
        class Input:
            def __init__(self, data, drift=False):
                self.data, self.drift, self.calls = data, drift, 0
            def read_bytes(self):
                self.calls += 1
                return self.data + (b'x' if self.drift and self.calls == 2 else b'')
        paths = [Input(p.read_bytes(), i == 1) for i, p in
                 enumerate((verify.BIN, verify.SOURCE, verify.CANDIDATE, verify.SNAPSHOT))]
        with patch.object(verify, 'check_raw', side_effect=RuntimeError('injected')):
            errors = verify.verify_inputs(paths)
        self.assertTrue(any('injected' in e for e in errors), errors)
        self.assertTrue(any('input changed' in e for e in errors), errors)
        self.assertEqual([p.calls for p in paths], [2, 2, 2, 2])

    def test_pre_read_error_does_not_skip_other_reads(self):
        class Input:
            def __init__(self, fail=False): self.fail, self.calls = fail, 0
            def read_bytes(self):
                self.calls += 1
                if self.fail: raise OSError('injected')
                return b'bytes'
        paths = [Input(True), Input(), Input(), Input()]
        self.assertTrue(verify.verify_inputs(paths))
        self.assertEqual([p.calls for p in paths], [2, 2, 2, 2])


if __name__ == '__main__':
    unittest.main()
