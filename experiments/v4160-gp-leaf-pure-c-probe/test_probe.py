import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import probe

HERE = Path(__file__).resolve().parent

class GuardTests(unittest.TestCase):
    def setUp(self):
        self.cases = json.loads((HERE / 'results' / 'summary.json').read_text())['cases']
        # Explicitly migrate legacy metadata from IDs; the stored JSON is unchanged.
        for case in self.cases:
            key = case['id']
            for visibility, config in probe.EXPECTED:
                for variant in probe.VARIANT_NAMES:
                    if key in (f'c_{visibility}_{config}_{variant}', f'cpp_{visibility}_{config}_{variant}'):
                        case.update(visibility=visibility, config=config, variant=variant)

    def test_original_matrix(self):
        self.assertEqual(probe.check_results(self.cases), [])

    def test_legacy_metadata_and_mismatches_rejected(self):
        legacy = json.loads((HERE / 'results' / 'summary.json').read_text())['cases']
        self.assertTrue(any('invalid expectation/result' in error for error in probe.check_results(legacy)))
        for field, value in (('visibility', 'default'), ('config', 'pic_gp'), ('variant', 'wrong_gp')):
            cases = copy.deepcopy(self.cases)
            case = cases[0]
            # Pick a valid alternate value even if the first case changes ordering.
            if case[field] == value:
                value = {'visibility': 'hidden', 'config': 'static_gp', 'variant': 'normal'}[field]
            case[field] = value
            with self.subTest(field=field):
                self.assertEqual(probe.check_results(cases), [
                    f"{case['id']}: invalid expectation/result: case id disagrees with configuration"
                ])

    def test_mutated_matrix_rejected(self):
        expected = copy.deepcopy(probe.EXPECTED)
        row = list(expected['hidden', 'static_gp'])
        row[0] = (False, True)
        expected['hidden', 'static_gp'] = tuple(row)
        self.assertTrue(probe.check_results(self.cases, expected))
        del expected['default', 'pic_gp']
        self.assertTrue(probe.check_results(self.cases, expected))

    def test_each_leaf_exact_flip_rejected(self):
        self.assertEqual(len(self.cases), 80)
        self.assertEqual(probe.check_results(self.cases), [])
        for case in self.cases:
            for leaf in ('d190', 'f992'):
                with self.subTest(case=case['id'], leaf=leaf):
                    result = case['results'][leaf]
                    original = result['exact']
                    self.assertIs(type(original), bool)
                    try:
                        result['exact'] = not original
                        wanted = probe.EXPECTED[case['visibility'], case['config']][
                            probe.VARIANT_NAMES.index(case['variant'])]
                        actual = tuple(case['results'][name]['exact'] for name in ('d190', 'f992'))
                        self.assertEqual(probe.check_results(self.cases), [
                            f"{case['id']}: expected {wanted}, got {actual}"
                        ])
                    finally:
                        result['exact'] = original
                    self.assertEqual(probe.check_results(self.cases), [])

    def test_each_missing_case_rejected(self):
        self.assertEqual(len(self.cases), 80)
        self.assertEqual(probe.check_results(self.cases), [])
        for index in range(len(self.cases)):
            case = self.cases[index]
            with self.subTest(case=case['id']):
                removed = self.cases.pop(index)
                try:
                    self.assertEqual(probe.check_results(self.cases), [
                        f"case coverage: missing={[case['id']]}, extra=[]"
                    ])
                finally:
                    self.cases.insert(index, removed)
                self.assertEqual(probe.check_results(self.cases), [])

    def test_bad_result_and_coverage_rejected(self):
        cases = copy.deepcopy(self.cases)
        cases[0]['results']['d190']['exact'] = not cases[0]['results']['d190']['exact']
        self.assertTrue(probe.check_results(cases))
        self.assertTrue(probe.check_results(self.cases[:-1]))
        self.assertTrue(probe.check_results(self.cases + self.cases[:1]))

    def test_mismatch_exits_nonzero_and_keeps_report(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / 'new-output'
            code = ("import probe, sys; "
                    "row = list(probe.EXPECTED['hidden', 'static_gp']); "
                    "row[0] = (False, True); "
                    "probe.EXPECTED['hidden', 'static_gp'] = tuple(row); "
                    "sys.argv = ['probe.py', '--out', sys.argv[1]]; probe.main()")
            flags = ['-O'] if not __debug__ else []
            result = subprocess.run([sys.executable, *flags, '-B', '-c', code, str(out)], cwd=HERE, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            report = json.loads((out / 'summary.json').read_text())
            self.assertFalse(report['passed'])
            self.assertEqual(len(report['cases']), 80)
            self.assertTrue(any('c_hidden_static_gp_normal' in e for e in report['errors']))

    def test_wrong_output_exits_nonzero_and_keeps_report(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / 'new-output'
            code = ("import probe, sys\n"
                    "original = probe.section\n"
                    "def altered(data, name):\n"
                    "    address, payload = original(data, name)\n"
                    "    return address, payload + b'\\x00' if name == '.leaf_d190' else payload\n"
                    "probe.section = altered\n"
                    "sys.argv = ['probe.py', '--out', sys.argv[1]]\n"
                    "probe.main()\n")
            flags = ['-O'] if not __debug__ else []
            result = subprocess.run([sys.executable, *flags, '-B', '-c', code, str(out)], cwd=HERE, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            report = json.loads((out / 'summary.json').read_text())
            self.assertFalse(report['passed'])
            self.assertEqual(len(report['cases']), 80)
            self.assertTrue(any('c_hidden_static_gp_normal' in e for e in report['errors']))

    def test_existing_output_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / 'existing-output'
            out.mkdir()
            marker = out / 'marker'
            content = b'existing output must remain intact\x00\xff'
            marker.write_bytes(content)
            flags = ['-O'] if not __debug__ else []
            result = subprocess.run([sys.executable, *flags, '-B', str(HERE / 'probe.py'), '--out', str(out)], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('FileExistsError:', result.stderr)
            self.assertIn(repr(str(out)), result.stderr)
            self.assertEqual(marker.read_bytes(), content)
            self.assertEqual(list(out.iterdir()), [marker])

if __name__ == '__main__':
    unittest.main()
