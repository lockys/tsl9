import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess
import types
import probe


class EnvironmentTest(unittest.TestCase):
    def test_compile_and_host_receive_clean_isolated_environment(self):
        with tempfile.TemporaryDirectory() as root:
            work = Path(root) / 'child'
            work.mkdir()
            polluted = {name.lower(): str(Path(root) / 'outside') for name in probe.INJECT_ENV}
            polluted.update({'PATH': 'system-path', 'INCLUDE': 'system-include',
                             'LIB': 'system-lib', 'tmp': 'outside', 'temp': 'outside',
                             'tmpdir': 'outside'})
            original = dict(polluted)
            commands = []
            with patch.object(probe.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, '', '')) as mock:
                probe.run(probe.host_command('cl', 'c', 'c11', 0, work), commands, work, polluted)
                probe.run([work / 'host.exe'], commands, work, polluted)
            self.assertEqual(polluted, original)
            self.assertEqual(mock.call_count, 2)
            for call in mock.call_args_list:
                env = call.kwargs['env']
                self.assertFalse(probe.INJECT_ENV.intersection(k.upper() for k in env))
                self.assertEqual([env[k] for k in ('TMP', 'TEMP', 'TMPDIR')], [str(work)] * 3)
                self.assertEqual([env[k] for k in ('PATH', 'INCLUDE', 'LIB')],
                                 ['system-path', 'system-include', 'system-lib'])
                self.assertEqual(call.kwargs['cwd'], work)
            argv = mock.call_args_list[0].args[0]
            self.assertIn('/Fo' + str(work) + os.sep, argv)
            self.assertIn('/Fe:' + str(work / 'host.exe'), argv)
            self.assertEqual(mock.call_args_list[1].args[0], [str(work / 'host.exe')])


class MainTest(unittest.TestCase):
    def exercise(self, missing=False, tamper=None):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            tools = root / 'tools'
            tools.mkdir()
            for name in ('clang.exe', 'ld.lld.exe', 'cl.exe'):
                (tools / name).write_bytes(b'tool')
            binary = root / 'reference'
            binary.write_bytes(b'reference')
            old = types.SimpleNamespace(BIN=binary, TOOLS=tools,
                reference=lambda b: (b'ref', {}), section=lambda b, t: b'section',
                difference=lambda a, b: {})
            guard = types.SimpleNamespace(host_executable=lambda p: 'guard')
            calls = []
            def fake_run(args, **kwargs):
                cwd = Path(kwargs['cwd'])
                env = kwargs['env']
                self.assertFalse(probe.INJECT_ENV.intersection(k.upper() for k in env))
                self.assertEqual([env[k] for k in ('TMP', 'TEMP', 'TMPDIR')], [str(cwd)] * 3)
                self.assertTrue(kwargs['capture_output'])
                self.assertTrue(kwargs['text'])
                calls.append((args, cwd))
                if args[0] == str(tools / 'cl.exe'):
                    if tamper == 'compile': (cwd / 'model.h').write_bytes(b'tampered')
                    (cwd / 'host.exe').write_bytes(b'host')
                elif args[0].endswith('host.exe'):
                    if tamper == 'host': (cwd / 'test.c').write_bytes(b'tampered')
                    mutant = cwd.name.endswith('mutant')
                    return subprocess.CompletedProcess(args, int(mutant), '' if mutant else '67584 cases passed\n', 'frame mismatch at 52\n' if mutant else '')
                else:
                    output = Path(args[args.index('-o') + 1])
                    output.write_bytes(b'object')
                    if tamper == 'compiler' and output.name == 'c11-3-Oz.elf':
                        (tools / 'cl.exe').write_bytes(b'changed tool')
                return subprocess.CompletedProcess(args, 0, '', '')
            def fake_load(path, digest):
                return old if path.name == 'probe.py' else guard
            with patch.object(probe, 'load', side_effect=fake_load), \
                 patch.object(probe, 'HELPERS', {}), \
                 patch.object(probe.shutil, 'which', return_value=None if missing else str(tools / 'cl.exe')), \
                 patch.object(probe.subprocess, 'run', side_effect=fake_run), \
                 patch.dict(os.environ, {'CL': 'injected', '_link_': 'injected', 'CcC_Override_Options': 'injected', 'PATH': str(tools)}):
                if missing or tamper:
                    error = 'configured MSVC' if missing else 'host compiler changed' if tamper == 'compiler' else 'host source changed'
                    with self.assertRaisesRegex(ValueError, error):
                        probe.main()
                else:
                    report = probe.main()
                    self.assertTrue(report['bounded_checks_passed'])
                    self.assertEqual(len(report['host_tests']), 12)
                    self.assertEqual(len(report['cases']), 32)
                    self.assertEqual(len(calls), 88)
                    self.assertEqual(sum(args[0] == str(tools / 'clang.exe') for args, _ in calls), 32)
            if missing: self.assertEqual(calls, [])
            if tamper == 'compiler':
                self.assertFalse(any(cwd.name.startswith('host-c++17') for _, cwd in calls))

    def test_full_mocked_main(self): self.exercise()
    def test_missing_compiler_fails_before_subprocess(self): self.exercise(missing=True)
    def test_sources_changed_by_compiler(self): self.exercise(tamper='compile')
    def test_sources_changed_by_host(self): self.exercise(tamper='host')
    def test_compiler_changed_between_languages(self): self.exercise(tamper='compiler')


if __name__ == '__main__':
    unittest.main()
