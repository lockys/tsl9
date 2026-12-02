import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SCRIPT = Path(__file__).with_name('verify.py')

class MainTests(unittest.TestCase):
    def invoke(self, which, run, env):
        output = io.StringIO()
        with mock.patch('shutil.which', side_effect=which), mock.patch('subprocess.run', side_effect=run), mock.patch.dict(os.environ, env, clear=True), contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as exit_code:
                runpy.run_path(str(SCRIPT), run_name='__main__')
        self.assertEqual(exit_code.exception.code, 1)
        return json.loads(output.getvalue())

    def test_missing_compiler_starts_no_process(self):
        run = mock.Mock(side_effect=AssertionError('unexpected process'))
        report = self.invoke(lambda _: None, run, {'PATH': ''})
        self.assertFalse(report['bounded_checks_passed'])
        self.assertFalse(report['passed'])
        self.assertIn('configured MSVC cl required', report['error'])
        run.assert_not_called()

    def test_matrix_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            cc = Path(tmp) / 'cl.exe'
            cc.write_bytes(b'mock compiler')
            poisoned = {'PATH': tmp, 'Keep': 'yes', 'cl': 'bad', '_cL_': 'bad', 'liNK': 'bad', '_link_': 'bad', 'ccc_override_options': 'bad', 'cpath': 'bad', 'GCC_EXEC_PREFIX': 'bad', 'temp': 'bad', 'tmpdir': 'bad'}
            for failure in (None, 'compiler', 'host', 'source'):
                calls = []
                def run(args, **kw):
                    work = Path(kw['cwd']); env = kw['env']
                    self.assertEqual(kw['timeout'], 60)
                    self.assertEqual(next(v for k, v in env.items() if k.upper() == 'KEEP'), 'yes')
                    self.assertEqual({k for k in env if k.upper() in ('TMP', 'TEMP', 'TMPDIR')}, {'TMP', 'TEMP', 'TMPDIR'})
                    for k in ('TMP', 'TEMP', 'TMPDIR'): self.assertEqual(env[k], str(work))
                    for k in ('CL', '_CL_', 'LINK', '_LINK_', 'CCC_OVERRIDE_OPTIONS', 'CPATH', 'GCC_EXEC_PREFIX'):
                        self.assertFalse(any(key.upper() == k for key in env))
                    is_compile = str(args[0]) == str(cc)
                    calls.append((work, is_compile))
                    if is_compile:
                        self.assertIn('/Fo' + str(work) + os.sep, args)
                        self.assertIn('/Fe:' + str(work / 'host.exe'), args)
                        if failure == 'compiler': return subprocess.CompletedProcess(args, 1, '', 'failure')
                        shutil.copyfile(sys.executable, work / 'host.exe')
                        if failure == 'source': (work / 'model.c').write_bytes(b'changed')
                        return subprocess.CompletedProcess(args, 0, '', '')
                    self.assertEqual(Path(args[0]), work / 'host.exe')
                    idx = (len(calls) // 2 - 1) % 8
                    if failure == 'host': return subprocess.CompletedProcess(args, 0, 'bad', '')
                    return subprocess.CompletedProcess(args, 0 if idx == 0 else 1, '65536 cases passed\n' if idx == 0 else '', '' if idx == 0 else 'mismatch\n')
                report = self.invoke(lambda _: str(cc), run, poisoned)
                self.assertFalse(report['passed'])
                self.assertEqual(report['bounded_checks_passed'], failure is None, report)
                if failure is None:
                    self.assertEqual(len(calls), 32)
                    self.assertEqual(len({p for p, compile_ in calls if compile_}), 16)
                    for a, b in zip(calls[::2], calls[1::2]): self.assertEqual((a[0], a[1], b[0], b[1]), (a[0], True, a[0], False))
                else:
                    self.assertIn('error', report)

if __name__ == '__main__': unittest.main()
