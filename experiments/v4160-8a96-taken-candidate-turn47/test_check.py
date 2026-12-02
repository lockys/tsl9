import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
SCRIPT = Path(__file__).with_name('check.py')
spec = importlib.util.spec_from_file_location('candidate_check', SCRIPT)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class CheckTests(unittest.TestCase):
    def test_cli(self):
        for optimized in (False, True):
            for args in ([], ['--unknown'], ['--force-false'], ['--force-false', '--unknown']):
                with self.subTest(optimized=optimized, args=args):
                    command = [sys.executable, '-B'] + (['-O'] if optimized else []) + [str(SCRIPT)] + args
                    proc = subprocess.run(command, capture_output=True, text=True, check=False)
                    self.assertEqual(proc.returncode, 1, proc.stderr)
                    result = json.loads(proc.stdout)
                    self.assertFalse(result['passed'])
                    self.assertEqual(result['source_identity'], 'unknown')
                    self.assertIn('pre', result)
                    self.assertIn('post', result)
                    if args:
                        self.assertFalse(result['bounded_passed'])
                        self.assertNotIn('window_pc', result)
                    if '--unknown' in args:
                        self.assertIn('unsupported arguments', ' '.join(result['errors']))
                    if not args:
                        self.assertTrue(result['bounded_passed'], result)

    def test_bad_pin_and_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            image = Path(tmp) / 'image.bin'
            candidate = Path(tmp) / 'candidate.c'
            data = bytearray(76800)
            data[0xa96:0xa9e] = bytes.fromhex('83 d7 a1 09 63 92 27 03')
            image.write_bytes(data)
            candidate.write_bytes(b'uint16_t gp_read_154 (uint32_t)gp_read_154')
            with patch.object(check, 'BIN', image), patch.object(check, 'CANDIDATE', candidate), \
                 patch.object(check, 'BIN_SHA', check.digest(data)), \
                 patch.object(check, 'CANDIDATE_SHA', check.digest(candidate.read_bytes())):
                with patch.object(check, 'BIN_SHA', 'bad pin'):
                    result = check.run()
                self.assertFalse(result['bounded_passed'])
                self.assertFalse(result['passed'])
                self.assertEqual(result['pre'], result['post'])
                self.assertIn('pinned full BIN', ' '.join(result['errors']))
                self.assertNotIn('window_pc', result)

                original = check.check_window
                def drift(window):
                    original(window)
                    candidate.write_bytes(b'changed')
                with patch.object(check, 'check_window', side_effect=drift):
                    result = check.run()
                self.assertFalse(result['bounded_passed'])
                self.assertFalse(result['passed'])
                self.assertNotEqual(result['pre'], result['post'])
                self.assertIn('input changed during check', result['errors'])
                self.assertNotIn('window_pc', result)


if __name__ == '__main__':
    unittest.main()
