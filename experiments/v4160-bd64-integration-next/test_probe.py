import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

path = Path(__file__).with_name('probe.py')
spec = importlib.util.spec_from_file_location('bd64_probe', path)
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)

class NegativeTests(unittest.TestCase):
    def test_wrong_address_rejected(self):
        with self.assertRaisesRegex(ValueError, 'wrong data address'):
            p.check_target(bytes.fromhex('170500200345f51a8280'), 0x2000cf13)
    def test_missing_definition_rejected(self):
        with self.assertRaisesRegex(ValueError, 'missing or non-unique'):
            p.remove(b'no BD64 definition')
    def test_wrong_bytes_rejected(self):
        with self.assertRaisesRegex(ValueError, 'target bytes'):
            p.check_target(bytes(10), 0x2000bf13)
    def test_duplicate_definition_rejected(self):
        with self.assertRaisesRegex(ValueError, 'missing or non-unique'):
            p.remove(p.BLOCK + p.BLOCK)

class OutputTests(unittest.TestCase):
    def test_success_and_failure_diagnostics_are_redacted(self):
        secret = r'C:\Users\private\tools\compiler.exe'
        for code in (0, 1):
            with self.subTest(code=code), patch.object(p.subprocess, 'run') as run:
                run.return_value = subprocess.CompletedProcess([], code, secret, '/home/private/secret.c')
                result = p.run([secret, '/home/private/source.c'], Path('.'))
                self.assertEqual(result, {'argv': ['<tool>', '<arg>'], 'returncode': code,
                                          'stdout': '<redacted>', 'stderr': '<redacted>'})
                self.assertNotIn('private', json.dumps(result))

    def test_top_level_failure_does_not_print_exception(self):
        script = ("import runpy, sys; from unittest.mock import patch; "
                  "sys.argv = ['probe.py']; "
                  "patch('pathlib.Path.read_bytes', side_effect=OSError('C:/Users/private/secret')).start(); "
                  "runpy.run_path(" + repr(str(path)) + ", run_name='__main__')")
        result = subprocess.run([sys.executable, '-c', script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.assertEqual(result.stderr, 'FAIL: <redacted>\n')

if __name__ == '__main__':
    unittest.main()
