import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

VERIFY = Path(__file__).with_name('verify.py')


def load_verify():
    spec = importlib.util.spec_from_file_location('opaque_verify', VERIFY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ReceiptTests(unittest.TestCase):
    def test_normal_and_optimized(self):
        for flags in ([], ['-O']):
            with self.subTest(flags=flags):
                p = subprocess.run([sys.executable, *flags, '-B', str(VERIFY)],
                                   capture_output=True, text=True, timeout=300)
                self.assertEqual(p.returncode, 1, p.stderr)
                self.assertEqual(json.loads(p.stdout.splitlines()[-1]), {
                    'model_checks_passed': True, 'passed': False,
                    'firmware_executed': False, 'hardware': False})
                self.assertEqual(p.stderr, '')
                for mode in ('c', 'cpp'):
                    for case in ('model', 'mutant 1', 'mutant 2', 'mutant 3'):
                        self.assertIn(f'{mode} {case} verified', p.stdout)

    def test_compiler_run_environment_and_exact_snapshots(self):
        for changed in (None, 'model.c', 'test.c'):
            with self.subTest(changed=changed), tempfile.TemporaryDirectory() as tmp:
                fixture = Path(tmp)
                for name in ('model.c', 'test.c'):
                    (fixture / name).write_bytes((VERIFY.parent / name).read_bytes().replace(b'\r\n', b'\n'))
                verify = load_verify()
                real_run = subprocess.run
                compilations = []
                executions = []

                def run(cmd, **kwargs):
                    if len(cmd) > 1 and any(str(arg).endswith('model.c') for arg in cmd):
                        stage = Path(kwargs['cwd'])
                        compilations.append(cmd)
                        for key in ('TMP', 'TEMP', 'TMPDIR'):
                            self.assertEqual(kwargs['env'][key], str(stage))
                        self.assertEqual((stage / 'test.c').read_bytes(), (fixture / 'test.c').read_bytes())
                        if len(compilations) in (1, 5):
                            self.assertEqual((stage / 'model.c').read_bytes(), (fixture / 'model.c').read_bytes())
                    result = real_run(cmd, **kwargs)
                    if len(cmd) == 1 and Path(cmd[0]).name == 'host-test.exe':
                        executions.append(cmd)
                        if changed and len(executions) == 8:
                            path = fixture / changed
                            path.write_bytes(path.read_bytes().replace(b'\n', b'\r\n'))
                    return result

                with mock.patch.object(verify, 'H', fixture), mock.patch.dict(os.environ), \
                     mock.patch.object(verify.subprocess, 'run', side_effect=run), contextlib.redirect_stdout(io.StringIO()):
                    if changed:
                        with self.assertRaisesRegex(RuntimeError, 'snapshot changed'):
                            verify.main()
                    else:
                        verify.main()
                self.assertEqual(len(compilations), 8)
                self.assertEqual(len(executions), 8)

    def test_guard_rejection_and_after_check(self):
        for scenario in ('non-native', 'changed'):
            with self.subTest(scenario=scenario):
                verify = load_verify()
                real_pinned = verify.pinned_module
                real_run = subprocess.run
                executions = []
                guard_calls = []

                def pinned(path):
                    result = real_pinned(path)
                    if path == verify.GUARD:
                        real_guard = result['host_executable']
                        def guard(exe):
                            guard_calls.append(exe)
                            return real_guard(exe)
                        result['host_executable'] = guard
                    return result

                def run(cmd, **kwargs):
                    is_executable = len(cmd) == 1 and Path(cmd[0]).name == 'host-test.exe'
                    if is_executable:
                        executions.append(cmd)
                        if scenario == 'non-native':
                            self.fail('synthetic RISC-V file must not be executed')
                    result = real_run(cmd, **kwargs)
                    if (scenario == 'non-native' and len(cmd) > 1
                            and any(str(arg).endswith('model.c') for arg in cmd)):
                        self.assertEqual(result.returncode, 0)
                        self.assertEqual(result.stderr, b'')
                        # A complete synthetic ELF32 header, e_machine = EM_RISCV (243).
                        elf = bytearray(52)
                        elf[:7] = b'\x7fELF\x01\x01\x01'
                        elf[16:20] = b'\x02\x00\xf3\x00'
                        (Path(kwargs['cwd']) / 'host-test.exe').write_bytes(elf)
                    if is_executable and scenario == 'changed':
                        with Path(cmd[0]).open('ab') as output:
                            output.write(b'changed after execution')
                    return result

                with mock.patch.dict(os.environ), mock.patch.object(verify, 'pinned_module', side_effect=pinned), \
                     mock.patch.object(verify.subprocess, 'run', side_effect=run), contextlib.redirect_stdout(io.StringIO()):
                    error = ValueError if scenario == 'non-native' else RuntimeError
                    message = ('^RISC-V ELF is prohibited from host execution$' if scenario == 'non-native'
                               else '^executable changed$')
                    with self.assertRaisesRegex(error, message):
                        verify.main()
                self.assertEqual(len(guard_calls), 1 if scenario == 'non-native' else 2)
                self.assertEqual(len(executions), 0 if scenario == 'non-native' else 1)

    def test_failure_receipt_is_distinct(self):
        env = dict(os.environ, CC='compiler-that-does-not-exist-opaque-third')
        p = subprocess.run([sys.executable, '-B', str(VERIFY)], env=env,
                           capture_output=True, text=True, timeout=300)
        self.assertEqual(p.returncode, 1)
        result = json.loads(p.stderr.splitlines()[-1])
        self.assertFalse(result['passed'])
        self.assertFalse(result['model_checks_passed'])
        self.assertIn('error', result)


if __name__ == '__main__':
    unittest.main()
