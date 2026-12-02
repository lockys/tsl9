"""In-process unit tests; importing the verifier is not a security sandbox."""
import importlib.util
import json
import sys
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('verify_145a0', HERE / 'verify.py')
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)


class CliTests(unittest.TestCase):
    def test_real_cli_reports_bounded_only_in_normal_and_optimized_modes(self):
        for options in ([], ['-O']):
            with self.subTest(options=options):
                result = subprocess.run([sys.executable, '-B', *options, str(HERE / 'verify.py')],
                                        capture_output=True, text=True, timeout=180)
                self.assertEqual(result.returncode, 1, result.stderr)
                report = json.loads(result.stdout)
                self.assertIs(report['bounded_checks_passed'], True)
                self.assertIs(report['passed'], False)

    def test_cli_reports_controlled_compiler_failure(self):
        # Inject into the real script at main entry; run_path still executes its
        # unmodified __main__ reporting and exit path. No production flag is added.
        harness = '''
import runpy, sys
from unittest.mock import Mock

def fail(*args, **kwargs):
    print("controlled compiler mock called", file=sys.stderr)
    raise RuntimeError("controlled compiler failure")

def inject(frame, event, arg):
    if event == "call" and frame.f_code.co_name == "main" and frame.f_code.co_filename == sys.argv[1]:
        frame.f_globals["compile_host"] = Mock(side_effect=fail)
        sys.settrace(None)
    return inject

sys.settrace(inject)
runpy.run_path(sys.argv[1], run_name="__main__")
'''
        for options in ([], ['-O']):
            with self.subTest(options=options):
                result = subprocess.run([sys.executable, '-B', *options, '-c', harness, str(HERE / 'verify.py')],
                                        capture_output=True, text=True, timeout=180)
                self.assertEqual(result.returncode, 1, result.stderr)
                report = json.loads(result.stdout)
                self.assertIs(report['bounded_checks_passed'], False)
                self.assertIs(report['passed'], False)
                self.assertEqual(report['error'], 'controlled compiler failure')
                self.assertIn('controlled compiler mock called', result.stderr)


class SnapshotTests(unittest.TestCase):
    def test_each_pin_rejects_memory_mutation_before_any_exec(self):
        helper = verify.R / 'experiments/tsl9-v4160-flash-register-prefix/verify_host.py'
        portable = verify.R / 'scripts/portable_verify.py'
        original = {p: p.read_bytes() for p in (helper, portable)}
        for p in (helper, portable):
            with self.subTest(path=p):
                mutated = dict(original)
                mutated[p] += b'\n# controlled mutation\n'
                calls = []
                with self.assertRaisesRegex(RuntimeError, 'helper identity'):
                    verify.load_helpers(mutated, helper, portable, lambda *args: calls.append(args))
                self.assertEqual(calls, [])

    def test_compiler_failure_reports_both_streams(self):
        result = subprocess.CompletedProcess(['cc'], 1, b'compiler stdout', b'compiler stderr')
        with patch.object(verify.subprocess, 'run', return_value=result):
            with self.assertRaises(RuntimeError) as error:
                verify.compile_host(['cc'], HERE, {})
        self.assertIn('compiler stdout', str(error.exception))
        self.assertIn('compiler stderr', str(error.exception))


if __name__ == '__main__':
    unittest.main()
