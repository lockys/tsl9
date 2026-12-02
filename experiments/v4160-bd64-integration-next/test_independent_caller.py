#!/usr/bin/env python3
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock
import independent_caller_probe as p


class CallerProbeTests(unittest.TestCase):
    def test_jal_decode_and_rejections(self):
        raw = bytes.fromhex('ef50bff0')
        self.assertEqual(p.jal_target(raw, p.PC), p.TARGET)
        with self.assertRaises(ValueError):
            p.target_check(raw, p.TARGET + 4)
        with self.assertRaises(ValueError):
            p.jal_target(b'\0' * 4, p.PC)
        with self.assertRaises(ValueError):
            p.jal_target(raw[:2], p.PC)

    def test_real_offline_probe(self):
        script = Path(__file__).with_name('independent_caller_probe.py')
        for optimize in (False, True):
            args = [sys.executable, '-B'] + (['-O'] if optimize else []) + [str(script)]
            result = subprocess.run(args, capture_output=True, timeout=120)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stderr, b'')
            report = json.loads(result.stdout)
            self.assertEqual(report['status'], 'INCOMPLETE_FAIL_CLOSED')
            self.assertEqual(report['python_optimize'], int(optimize))
            for lang in ('c', 'cpp'):
                case = report['cases'][lang]
                self.assertEqual(case['caller_target'], '0xbd64')
                self.assertEqual(case['target_bytes'], 'FAIL')
                self.assertEqual(case['wrong_caller_destination'], 'rejected')
                self.assertEqual(case['wrong_provider'], 'expected undefined symbol')
                self.assertEqual(case['duplicate_owner'], 'expected duplicate symbol')
            for secret in (str(script.parent), str(p.probe.CLANG.parent), str(Path.home())):
                self.assertNotIn(secret.lower(), result.stdout.decode().lower())

    def test_exception_does_not_escape_cli(self):
        script = Path(__file__).with_name('independent_caller_probe.py')
        result = subprocess.run([sys.executable, '-B', str(script), 'private-path-marker'], capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b'')
        self.assertEqual(result.stderr.strip(), b'FAIL: <redacted>')

    def test_missing_check_survives_optimization(self):
        with self.assertRaises(ValueError):
            p.need(False, 'failure')


if __name__ == '__main__':
    unittest.main()
