#!/usr/bin/env python3
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import shutil
import unittest
import source_forms_probe as p


class SourceFormsTests(unittest.TestCase):
    def test_reference_and_negative_controls(self):
        # Hard-coded fixture, not a claim that this test read or verified the BIN.
        reference = bytes.fromhex('170500200345f51a8280')
        self.assertTrue(p.evaluate(reference, reference, [])['true_match'])
        bad = bytes([reference[0] ^ 1]) + reference[1:]
        self.assertFalse(p.evaluate(reference, bad, [])['true_match'])
        self.assertFalse(p.evaluate(reference, reference, ['unresolved'])['true_match'])
        self.assertFalse(p.evaluate(bytes.fromhex('37d50020034535f18280'), reference, [])['address_match'])

    def test_real_compiler_and_linker_normal_and_optimized(self):
        script = Path(__file__).with_name('source_forms_probe.py')
        for optimized in (False, True):
            result = subprocess.run([sys.executable, '-B'] + (['-O'] if optimized else []) + [str(script)], capture_output=True, timeout=120)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stderr, b'')
            report = json.loads(result.stdout)
            self.assertEqual(report['python_optimize'], int(optimized))
            self.assertEqual(report['status'], 'INCOMPLETE_FAIL_CLOSED')
            self.assertEqual(report['reference'], '170500200345f51a8280')
            self.assertEqual(set(report['cases']), {
                lang + '/' + form for lang in ('c', 'cpp') for form in p.FORMS
            })
            for key, case in report['cases'].items():
                self.assertEqual(case['compile']['returncode'], 0, key)
                self.assertEqual(case['link']['returncode'], 0, key)
                self.assertEqual(case['target'], '0x2000bf13')
                self.assertEqual(case['size'], 10)
                self.assertEqual(case['bytes'], '37c50020034535f18280', key)
                self.assertFalse(case['bytes_match'])
                self.assertFalse(case['true_match'])
                self.assertEqual(case['linked_undefined'], [])
                self.assertEqual(case['linked_relocations'], 0)
                if 'extern_' in key:
                    self.assertEqual(case['object_relocations'], [
                        {'section': '.leaf', 'offset': 0, 'type': 26, 'addend': 0, 'symbol': 'record_flag_bd64'},
                        {'section': '.leaf', 'offset': 4, 'type': 27, 'addend': 0, 'symbol': 'record_flag_bd64'},
                    ], key)
                    self.assertEqual(case['object_undefined'], ['record_flag_bd64'])
                else:
                    self.assertEqual(case['object_relocations'], [])
                    self.assertEqual(case['object_undefined'], [])
            for lang in ('c', 'cpp'):
                case = report['cases'][lang+'/extern_scalar']
                self.assertFalse(case['wrong_reference']['bytes_match'])
                self.assertEqual(case['wrong_address']['bytes'], '37d50020034535f18280')
                self.assertEqual(case['wrong_address']['target'], '0x2000cf13')
                self.assertFalse(case['wrong_address']['address_match'])
            for secret in (str(script.parent), str(p.probe.CLANG.parent), str(Path.home())):
                self.assertNotIn(secret.lower(), result.stdout.decode().lower())

    def test_missing_modules_are_redacted(self):
        source = Path(__file__).parent
        with tempfile.TemporaryDirectory(prefix='private-marker-') as temp:
            directory = Path(temp)
            script = directory / 'source_forms_probe.py'
            shutil.copyfile(source / script.name, script)
            for optimized in (False, True):
                for include_probe in (False, True):
                    copied_probe = directory / 'probe.py'
                    if include_probe:
                        shutil.copyfile(source / 'probe.py', copied_probe)
                    else:
                        copied_probe.unlink(missing_ok=True)
                    result = subprocess.run(
                        [sys.executable, '-E', '-B'] + (['-O'] if optimized else []) + [str(script)],
                        cwd=directory, capture_output=True, timeout=30,
                    )
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, b'')
                    self.assertEqual(result.stderr.strip(), b'FAIL: <redacted>')

    def test_redacted_error(self):
        result = subprocess.run([sys.executable, '-B', str(Path(__file__).with_name('source_forms_probe.py')), 'private-marker'], capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b'')
        self.assertEqual(result.stderr.strip(), b'FAIL: <redacted>')


if __name__ == '__main__':
    unittest.main()
