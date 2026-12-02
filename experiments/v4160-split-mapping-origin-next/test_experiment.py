import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location('experiment', Path(__file__).with_name('experiment.py'))
experiment = importlib.util.module_from_spec(spec)
spec.loader.exec_module(experiment)


class Tests(unittest.TestCase):
    def test_missing_localappdata_fails_closed_in_subprocess(self):
        env = os.environ.copy()
        env.pop('LOCALAPPDATA', None)
        script = Path(__file__).with_name('experiment.py').resolve()
        for options in ([], ['-O']):
            with self.subTest(options=options):
                result = subprocess.run([sys.executable, '-B', *options, str(script)],
                                        env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stderr, '')
                self.assertEqual(json.loads(result.stdout), {
                    'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False,
                    'error': 'input_or_execution_error'})

    def test_serialized_output_rejects_paths_at_every_depth(self):
        for report in (
            {'tool_versions': {'clang.exe': 'clang /home/alice/private'}},
            {'tool_versions': {'clang.exe': r'clang C:\Users\alice\private'}},
            {'cases': {'c': {'mappings': [{'section': '/tmp/secret'}]}}},
            {'cases': {'c': {'mapping_by_section': {r'\\server\share\secret': 1}}}},
            {'cases': {'c': {'compile_key_args': ['-I../private']}}},
            {'cases': {'c': {'comparisons': {'left_only': [{'row': ['$d', 'C:private']}]}}}},
        ):
            with self.subTest(report=report), mock.patch.object(experiment, 'main', return_value=report):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    experiment.emit()
                self.assertEqual(json.loads(output.getvalue()), {
                    'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False,
                    'error': 'input_or_execution_error'})

    def test_output_allows_fixed_evidence_and_checks_types(self):
        experiment.validate_output({'baseline_sha256': {'c/feature-state-records/unit.o': 'abc'},
                                    'version': 'clang (https://android.googlesource.com/toolchain/llvm-project)',
                                    'section': '<SPECIAL:fff1>', 'rows': ['$d.1', 0, False]})
        for value in ({1: 'value'}, {'value': 1.5}, {'value': object()}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                experiment.validate_output(value)

    def test_controls_detected(self):
        self.assertEqual(len(experiment.controls()), 5)
        self.assertTrue(all(experiment.controls().values()))

    def test_mapping_multiset_retains_section_and_multiplicity(self):
        row = dict(name='$d.12', section='.comment', value=0, size=0, info=0, other=0)
        a = experiment.projection([row, row])
        b = experiment.projection([dict(row, name='$d.9')])
        self.assertEqual(experiment.differences(a, b)['left_only'][0]['count'], 1)
        self.assertNotEqual(a, experiment.projection([dict(row, section='<SPECIAL:fff1>'), row]))

    def test_main_rejects_helper_before_execution(self):
        with mock.patch.object(experiment, 'HELPER_PIN', '0' * 64), mock.patch('builtins.exec') as execute:
            with self.assertRaisesRegex(ValueError, 'helper pin'):
                experiment.main()
            execute.assert_not_called()

    def test_main_rejects_baseline_mismatch(self):
        pins = dict(experiment.BASELINE_PINS)
        pins[next(iter(pins))] = '0' * 64
        with mock.patch.object(experiment, 'BASELINE_PINS', pins):
            with self.assertRaisesRegex(ValueError, 'baseline pin'):
                experiment.main()

    def test_tool_failure_cleans_unique_temp_and_limits_environment(self):
        seen = []
        def fail(*args, **kwargs):
            seen.append((kwargs['cwd'], kwargs['env']))
            return mock.Mock(returncode=1)
        with mock.patch.object(experiment.subprocess, 'run', side_effect=fail):
            with self.assertRaisesRegex(ValueError, 'tool failed'):
                experiment.main()
        work, env = seen[0]
        self.assertFalse(work.exists())
        self.assertEqual(set(env) - {'SystemRoot', 'WINDIR', 'TEMP', 'TMP', 'TMPDIR'}, set())
        self.assertEqual(env['TEMP'], str(work))
        self.assertEqual(env['TMP'], str(work))
        self.assertEqual(env['TMPDIR'], str(work))

    def test_main_rejects_input_pin(self):
        with mock.patch.object(experiment, 'PINS', {'clang.exe': '0' * 64}):
            with self.assertRaisesRegex(ValueError, 'tool pin'):
                experiment.main()

    def test_need_works_in_optimized_mode(self):
        with self.assertRaises(ValueError):
            experiment.need(False, 'failure')


if __name__ == '__main__':
    unittest.main()
