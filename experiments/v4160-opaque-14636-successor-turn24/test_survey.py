import contextlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).with_name('survey.py')
spec = importlib.util.spec_from_file_location('survey', SCRIPT)
survey = importlib.util.module_from_spec(spec)
spec.loader.exec_module(survey)


def fixture():
    return bytes(survey.START - survey.BASE) + survey.WINDOW


class SurveyTest(unittest.TestCase):
    def test_normal_and_optimized(self):
        # Synthetic fixture: no target binary, hardware, or source tree required.
        program = '''
import importlib.util, pathlib, sys, tempfile
spec = importlib.util.spec_from_file_location('survey', sys.argv[1])
s = importlib.util.module_from_spec(spec); spec.loader.exec_module(s)
with tempfile.TemporaryDirectory() as d:
    s.BIN = pathlib.Path(d) / 'bin'
    s.SOURCE = pathlib.Path(d) / 'absent'
    data = bytes(s.START - s.BASE) + s.WINDOW
    s.BIN.write_bytes(data); s.PIN = s.digest(data)
    raise SystemExit(s.main())
'''
        for flags in (['-B'], ['-O', '-B']):
            with self.subTest(flags=flags):
                run = subprocess.run([sys.executable, *flags, '-c', program, str(SCRIPT)], capture_output=True, text=True)
                self.assertEqual(run.returncode, 1, run.stderr)
                result = json.loads(run.stdout)
                self.assertFalse(result['passed'])
                self.assertTrue(result['bounded_passed'], result)
                self.assertEqual(result['sha256_before'], result['sha256_after'])
                self.assertIsNone(result['source_sha256'])
                self.assertIsNone(result['source_sha256_after'])
                self.assertEqual(len(result['instructions']), 14)
                self.assertEqual(result['instructions'][-1]['target'], 0x82a8)

    def test_mutations_reach_guard(self):
        with mock.patch.object(survey, 'validate_window', wraps=survey.validate_window) as guard:
            survey.survey(fixture())
        self.assertEqual(guard.call_count, 1 + 8 * len(survey.WINDOW))
        for call in guard.call_args_list[1:]:
            with self.assertRaisesRegex(ValueError, '^window pin$'):
                survey.validate_window(call.args[0])

    def test_posthash_changes_even_on_failure(self):
        for scenario in ('changed', 'vanish', 'appear', 'bin_failure'):
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory() as d:
                binary, source = Path(d) / 'bin', Path(d) / 'source'
                binary.write_bytes(fixture())
                if scenario != 'appear':
                    source.write_bytes(b'original')
                def altered(data):
                    if scenario == 'changed':
                        source.write_bytes(b'changed')
                    elif scenario == 'vanish':
                        source.unlink()
                    elif scenario == 'appear':
                        source.write_bytes(b'appeared')
                    else:
                        binary.write_bytes(b'changed')
                        raise ValueError('instruction ledger or boundary')
                    return {'instructions': ['must not leak']}
                output = io.StringIO()
                with mock.patch.multiple(survey, BIN=binary, SOURCE=source, PIN=survey.digest(fixture()), survey=altered), contextlib.redirect_stdout(output):
                    self.assertEqual(survey.main(), 1)
                result = json.loads(output.getvalue())
                self.assertEqual(result, {'bounded_passed': False, 'passed': False,
                                          'error': 'BIN posthash mismatch' if scenario == 'bin_failure' else 'source posthash mismatch'})

    def test_present_source_and_unchanged_failure(self):
        with tempfile.TemporaryDirectory() as d:
            binary, source = Path(d) / 'bin', Path(d) / 'source'
            binary.write_bytes(fixture())
            source.write_bytes(b'present')
            with mock.patch.multiple(survey, BIN=binary, SOURCE=source, PIN=survey.digest(fixture())):
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    survey.main()
                result = json.loads(output.getvalue())
                self.assertEqual(result['source_sha256'], survey.digest(b'present'))
                self.assertEqual(result['source_sha256_after'], result['source_sha256'])
                with mock.patch.object(survey, 'survey', side_effect=ValueError('window pin')), contextlib.redirect_stdout(io.StringIO()) as output:
                    survey.main()
                self.assertEqual(json.loads(output.getvalue()), {'bounded_passed': False, 'passed': False, 'error': 'window pin'})

    def test_input_error_is_sanitized(self):
        with mock.patch.object(survey, 'snapshot', side_effect=OSError('secret path')), contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(survey.main(), 1)
        self.assertEqual(json.loads(output.getvalue()), {'bounded_passed': False, 'passed': False, 'error': 'posthash input error'})


if __name__ == '__main__':
    unittest.main()
