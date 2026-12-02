"""Fixed inventory, execute verified source bytes, no pyc imports."""
import contextlib
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PROBE_SHA = '05380b8f68469eac84148b4238bb6ba9ba1738a6785a43d930f6b7b04747ef61'
source = (HERE / 'verify.py').read_bytes()
if hashlib.sha256(source).hexdigest() != PROBE_SHA:
    raise RuntimeError('probe source identity')
G = {'__name__': 'fixed_probe', '__file__': str(HERE / 'verify.py')}
exec(compile(source, str(HERE / 'verify.py'), 'exec'), G)
CLANG = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
LLD = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\ld.lld.exe')
ARGS = ['--clang', str(CLANG), '--lld', str(LLD)]


class Tests(unittest.TestCase):
    def test_01_real_probe_process(self):
        # Python executes the file as __main__ (no pyc); source checked before/after.
        command = [sys.executable, '-I', '-B', '-X', 'utf8']
        if sys.flags.optimize:
            command.append('-O')
        result = subprocess.run(command + [str(HERE / 'verify.py'), *ARGS], stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=240, check=False)
        self.assertEqual(hashlib.sha256((HERE / 'verify.py').read_bytes()).hexdigest(), PROBE_SHA)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stderr, b'')
        self.assertEqual(result.stdout.decode('utf-8').splitlines(), [
            '有限 C/C++ 編譯、連結與負例完成；TYPE25 section-symbol 為修改 fixture。',
            'INCOMPLETE_FAIL_CLOSED: 有限靜態連結不構成 formal ABI 或目標執行證據。'])
        self.assertNotIn(b'PASS', result.stdout)

    def test_02_late_real_failure_has_no_stage_output(self):
        original = G['invoke']
        calls = []
        def fail_late(tool, sha, args, cwd, env, success=True):
            calls.append((Path(cwd).name, [str(a) for a in args]))
            if len(calls) == 1:
                print('intermediate PASS')
            if Path(cwd).name == 'cpp' and any('duplicate.o' in str(a) for a in args):
                raise ValueError('late duplicate injection')
            return original(tool, sha, args, cwd, env, success)
        out, err = io.StringIO(), io.StringIO()
        with patch.dict(G, {'invoke': fail_late}), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(G['main'](ARGS), 1)
        self.assertTrue(any(mode == 'c' and any('duplicate.o' in a for a in args) for mode, args in calls))
        self.assertEqual(out.getvalue(), '')
        self.assertEqual(err.getvalue(), 'INCOMPLETE_FAIL_CLOSED: late duplicate injection\n')
        self.assertNotIn('PASS', out.getvalue() + err.getvalue())

    def test_03_missing_tool(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(G['main'](['--clang', 'missing', '--lld', str(LLD)]), 1)
        self.assertEqual(out.getvalue(), '')
        self.assertIn('absolute tool required', err.getvalue())

    def check_missing_output(self, target):
        original = G['invoke']
        missing = []
        def omit_output(tool, sha, args, cwd, env, success=True):
            output = Path(args[args.index('-o') + 1])
            if output.name == target and Path(cwd).name == 'c':
                self.assertFalse(output.exists())
                missing.append(output)
                if target == 'leaf.o':
                    include = Path(args[args.index('-isystem') + 1]) / 'stdint.h'
                    trace = ('. ' + str(include) + '\n').encode('utf-8')
                else:
                    trace = b''
                return subprocess.CompletedProcess([], 0, b'', trace)
            return original(tool, sha, args, cwd, env, success)
        out, err = io.StringIO(), io.StringIO()
        with patch.dict(G, {'invoke': omit_output}), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(G['main'](ARGS), 1)
        self.assertEqual(len(missing), 1)
        self.assertEqual(out.getvalue(), '')
        error = FileNotFoundError(2, os.strerror(2), str(missing[0]))
        self.assertEqual(err.getvalue(), 'INCOMPLETE_FAIL_CLOSED: ' + str(error) + '\n')
        self.assertNotIn('PASS', out.getvalue() + err.getvalue())

    def test_04_missing_compile_output(self):
        self.check_missing_output('leaf.o')

    def test_05_missing_link_output(self):
        self.check_missing_output('carrier.o')

    def test_06_timeout(self):
        out, err = io.StringIO(), io.StringIO()
        def timeout(*a, **k):
            raise subprocess.TimeoutExpired('clang', 120)
        with patch.dict(G, {'invoke': timeout}), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(G['main'](ARGS), 1)
        self.assertEqual(out.getvalue(), '')
        self.assertIn('timed out', err.getvalue())

    def test_07_hash_and_subprocess_contract(self):
        with self.assertRaisesRegex(ValueError, 'identity:'):
            G['pin'](HERE / 'verify.py', '0' * 64)
        p = subprocess.CompletedProcess(['tool'], 1, b'', b'fixture error')
        with patch('subprocess.run', return_value=p) as call:
            with self.assertRaisesRegex(ValueError, 'fixture error'):
                G['invoke'](CLANG, G['CLANG_SHA'], [], HERE, {})
        self.assertEqual(call.call_args.kwargs['stdin'], subprocess.DEVNULL)
        self.assertEqual(call.call_args.kwargs['timeout'], 120)


IDS = ['__main__.Tests.' + name for name in (
    'test_01_real_probe_process', 'test_02_late_real_failure_has_no_stage_output',
    'test_03_missing_tool', 'test_04_missing_compile_output', 'test_05_missing_link_output',
    'test_06_timeout', 'test_07_hash_and_subprocess_contract')]

if __name__ == '__main__':
    suite = unittest.TestLoader().loadTestsFromNames(IDS)
    def flatten(s):
        for item in s:
            if isinstance(item, unittest.TestSuite):
                yield from flatten(item)
            else:
                yield item
    if [t.id() for t in flatten(suite)] != IDS or len(IDS) != len(set(IDS)):
        print('FAIL: test inventory mismatch', file=sys.stderr)
        sys.exit(1)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.skipped or result.testsRun != len(IDS):
        sys.exit(1)
