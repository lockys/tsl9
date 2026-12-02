import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('opaque_verify', HERE / 'verify.py')
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


class VerificationTests(unittest.TestCase):
    def test_real_guard_rejects_nonhost_before_launch(self):
        namespace = {'__file__': str(v.GUARD), '__name__': 'test_guard'}
        code = v.GUARD.read_bytes()
        self.assertEqual(v.sha(code), v.GUARD_PIN)
        exec(compile(code, str(v.GUARD), 'exec'), namespace)
        with tempfile.TemporaryDirectory() as td:
            executable = Path(td) / 'not-host'
            data = bytearray(64)
            data[:6] = b'\x7fELF\x02\x01'
            data[18:20] = (243).to_bytes(2, 'little')  # RISC-V
            executable.write_bytes(data)
            with mock.patch.object(v, 'command') as launch:
                with self.assertRaises(ValueError):
                    v.run_host(namespace, executable, td, {})
                launch.assert_not_called()

    def test_exact_mutant_results(self):
        expected_results = {
            'wrap': b'mismatch 65535 0 0',
            'comparison': b'mismatch 0 0 0',
            'signedness': b'mismatch 0 2 0',
            'order': b'mismatch 0 0 0',
        }
        self.assertEqual(v.EXPECTED_MISMATCH, expected_results)
        for name, expected in expected_results.items():
            good = subprocess.CompletedProcess([], 1, b'', expected + os.linesep.encode())
            v.check_result(good, name)
            for stderr in (b'mismatch other\n', good.stderr + b'extra', good.stderr.replace(b'mismatch', b'mismatcH')):
                with self.assertRaises(RuntimeError):
                    v.check_result(subprocess.CompletedProcess([], 1, b'', stderr), name)
            for rc, stdout in ((0, b''), (2, b''), (1, b'extra')):
                with self.assertRaises(RuntimeError):
                    v.check_result(subprocess.CompletedProcess([], rc, stdout, good.stderr), name)

    def test_real_host_guard_before_and_after(self):
        guard = {'__file__': str(v.GUARD), '__name__': 'test_guard'}
        code = v.GUARD.read_bytes()
        self.assertEqual(v.sha(code), v.GUARD_PIN)
        exec(compile(code, str(v.GUARD), 'exec'), guard)
        helper = {'__file__': str(v.HELPER), '__name__': 'test_helper'}
        exec(compile(v.HELPER.read_bytes(), str(v.HELPER), 'exec'), helper)
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            cc, env, msvc = helper['compiler_for']('c')
            source = folder / 'safe.c'
            source.write_text('int main(void) { return 0; }\n')
            exe = folder / ('safe.exe' if os.name == 'nt' else 'safe')
            args = [cc, '/nologo', source, '/Fe:' + str(exe)] if msvc else [cc, source, '-o', exe]
            built = subprocess.run(args, cwd=folder, env=env, capture_output=True, timeout=120)
            self.assertEqual((built.returncode, built.stderr), (0, b''))
            original = exe.read_bytes()
            real_guard = guard['host_executable']
            real_command = v.command
            for action in ('unchanged', 'replace', 'delete'):
                exe.write_bytes(original)
                events = []
                def checked(path):
                    events.append('guard')
                    return real_guard(path)
                def launched(*args):
                    events.append('launch')
                    result = real_command(*args)
                    if action == 'replace':
                        exe.write_bytes(original + b'changed')
                    elif action == 'delete':
                        exe.unlink()
                    return result
                with mock.patch.object(v, 'command', side_effect=launched):
                    if action == 'unchanged':
                        self.assertEqual(v.run_host({'host_executable': checked}, exe, folder, env).returncode, 0)
                    else:
                        with self.assertRaises((RuntimeError, FileNotFoundError)):
                            v.run_host({'host_executable': checked}, exe, folder, env)
                self.assertEqual(events, ['guard', 'launch', 'guard'])

    def test_compile_error_and_changed_source_stop(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            for name in v.SOURCES:
                (folder / name).write_bytes((HERE / name).read_bytes())
            guard = folder / 'guard.py'
            guard.write_text('')
            helper = folder / 'helper.py'
            helper.write_text('def compiler_for(lang):\n return (__file__, {}, False)\n')
            ok = subprocess.CompletedProcess([], 0, b'', b'')
            bad = subprocess.CompletedProcess([], 1, b'', b'error')
            with mock.patch.object(v, 'HERE', folder), mock.patch.object(v, 'GUARD', guard), \
                 mock.patch.object(v, 'GUARD_PIN', v.sha(guard.read_bytes())), \
                 mock.patch.object(v, 'HELPER', helper), mock.patch.object(v, 'check_evidence'), \
                 mock.patch.object(v, 'run_host') as run:
                with mock.patch.object(v, 'command', side_effect=[ok, bad]):
                    with self.assertRaisesRegex(RuntimeError, 'compilation failed'):
                        v.verify()
                    run.assert_not_called()
                with mock.patch.object(v, 'command', side_effect=[ok, subprocess.CompletedProcess([], 0, b'', b'warning')]):
                    with self.assertRaisesRegex(RuntimeError, 'stderr not empty'):
                        v.verify()
                    run.assert_not_called()
                calls = iter([ok, bad])
                def mutate(*args):
                    result = next(calls)
                    if result is bad:
                        (folder / 'model.h').write_text('changed')
                    return result
                with mock.patch.object(v, 'command', side_effect=mutate):
                    with self.assertRaisesRegex(RuntimeError, 'source changed'):
                        v.verify()

    def test_end_to_end_normal_and_optimized_are_fail_closed(self):
        for options in ([], ['-O']):
            with self.subTest(options=options):
                p = subprocess.run([sys.executable, '-B', *options, str(HERE / 'verify.py')],
                                   capture_output=True, timeout=180, env=os.environ.copy())
                self.assertEqual(p.returncode, 1, p.stderr)
                self.assertIn(b'C and C++ tests completed', p.stdout)
                self.assertIn(b'overall status: FAIL-CLOSED', p.stderr)
                self.assertEqual(p.stdout.count(b'host check before:'), 12)
                self.assertEqual(p.stdout.count(b'host check after:'), 12)


if __name__ == '__main__':
    unittest.main()
