#!/usr/bin/env python3
import runpy
from pathlib import Path
import subprocess
import sys
import unittest

P = runpy.run_path(str(Path(__file__).with_name('probe.py')))


class ContractTests(unittest.TestCase):
    def test_real_compiler(self):
        report = P['run']()
        self.assertEqual(len(report['cases']), 12)
        for lang in ('c', 'cpp'):
            for case in P['CASES']:
                item = report['cases'][lang + '_' + case]
                self.assertEqual(item['argv'][1:1 + len(report['profiles'][lang])], report['profiles'][lang])
                self.assertEqual(item['exit'] == 0, case.endswith('control'))
                self.assertEqual(item['object_exists'], case.endswith('control'))

    def test_reject_false_positive_and_unrelated_failure(self):
        validate = P['validate']
        good = subprocess.CompletedProcess([], 0, b'', b'')
        bad = subprocess.CompletedProcess([], 1, b'', b'error: missing header')
        for result, success, exists in ((good, False, True), (bad, False, False),
                                        (bad, True, False), (good, True, False)):
            with self.assertRaises(ValueError):
                validate(result, success, exists)

    def test_pin_and_source(self):
        self.assertIn('extern "C"', P['source'](P['OWNER'], P['CANDIDATE']))
        old = P['check_pins'].__globals__['PINS']
        try:
            P['check_pins'].__globals__['PINS'] = {P['MANIFEST']: '0' * 64}
            with self.assertRaises(ValueError):
                P['check_pins']()
        finally:
            P['check_pins'].__globals__['PINS'] = old


if __name__ == '__main__':
    unittest.main()
