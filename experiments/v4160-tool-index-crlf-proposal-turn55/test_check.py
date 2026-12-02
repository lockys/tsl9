import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import check


class StrictDiffTests(unittest.TestCase):
    def setUp(self):
        self.source = {'x': b'\xef\xbb\xbffirst\r\nsecond\r\ntail\r\n'}
        self.good = (b'--- a/x\n+++ b/x\n@@ -1,2 +1,2 @@\n'
                     b' \xef\xbb\xbffirst\r\n-second\r\n+new\r\n')

    def test_crlf_bom_and_untouched(self):
        self.assertEqual(check.apply(self.good, self.source)['x'],
                         b'\xef\xbb\xbffirst\r\nnew\r\ntail\r\n')

    def test_rejections(self):
        cases = [self.good.replace(b'second\r\n', b'second\n'),
                 self.good.replace(b'\xef\xbb\xbf', b''),
                 self.good.replace(b'-second\r\n', b'-other\r\n'),
                 self.good.replace(b'-1,2 +1,2', b'-1,3 +1,2'),
                 self.good.replace(b'+1,2', b'+2,2'),
                 self.good + self.good, self.good.replace(b'a/x', b'a/y', 1),
                 self.good + b'junk\n', b'']
        for case in cases:
            with self.subTest(case=case), self.assertRaises(ValueError):
                check.apply(case, self.source)

    def test_header_like_body(self):
        p = b'--- a/x\n+++ b/x\n@@ -1 +1 @@\n--- a/\r\n+++ b/\r\n'
        self.assertEqual(check.apply(p, {'x': b'-- a/\r\n'})['x'], b'++ b/\r\n')

    def test_failure_clears_projection_even_after_apply(self):
        paths = {'proposal.patch': 'p', **{n: n for n in check.NAMES}}
        values = {'p': b'patch', **{n: b'original' for n in check.NAMES}}
        calls = []
        def fake_read(path):
            calls.append(path)
            if len(calls) > len(paths) and path == check.NAMES[-1]:
                return b'drift'
            return values[path]
        with patch.object(check, 'read', side_effect=fake_read), \
             patch.object(check, 'PATCH_SHA256', check.sha(b'patch')), \
             patch.object(check, 'apply', return_value={n: b'candidate' for n in check.NAMES}):
            report = check.check(paths)
        self.assertFalse(report['local_apply'])
        self.assertFalse(report['passed'])
        self.assertFalse(report['global_passed'])
        self.assertNotIn('projected_sha256', report)
        self.assertTrue(report['errors'])

    def test_reject_argument_clears_projection(self):
        paths = {'proposal.patch': 'p', **{n: n for n in check.NAMES}}
        with patch.object(check, 'read', return_value=b'patch'), \
             patch.object(check, 'PATCH_SHA256', check.sha(b'patch')), \
             patch.object(check, 'apply', return_value={n: b'candidate' for n in check.NAMES}):
            report = check.check(paths, ['unexpected'])
        self.assertFalse(report['local_apply'])
        self.assertNotIn('projected_sha256', report)


class CliTests(unittest.TestCase):
    directory = Path(__file__).resolve().parent

    def run_cli(self, optimized, *args):
        command = [sys.executable, '-B'] + (['-O'] if optimized else []) + list(args)
        result = subprocess.run(command, cwd=self.directory, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr, '')
        return json.loads(result.stdout)

    def assert_failure(self, report):
        self.assertFalse(report['passed'])
        self.assertFalse(report['global_passed'])
        self.assertFalse(report['local_apply'])
        self.assertTrue(report['errors'])
        self.assertEqual(set(report), {'passed', 'global_passed', 'local_apply', 'errors'})

    def test_real_cli(self):
        for optimized in (False, True):
            with self.subTest(optimized=optimized):
                report = self.run_cli(optimized, 'check.py')
                self.assertFalse(report['passed'])
                self.assertFalse(report['global_passed'])
                self.assertTrue(report['local_apply'])
                self.assertFalse(report['errors'])
                self.assertEqual(set(report['projected_sha256']), set(check.NAMES))
                self.assert_failure(self.run_cli(optimized, 'check.py', 'secret-argument'))

    def test_mocked_cli_failures(self):
        # Exercise main in a separate interpreter, including failures after partial work.
        script = '''import sys
from unittest.mock import patch
import check
mode = sys.argv[1]
sys.argv = ['check.py']
calls = 0
def read(path):
    global calls
    calls += 1
    if mode == 'missing' and calls == 2:
        raise OSError('secret input hash and path')
    if mode == 'drift' and calls == 6:
        return b'changed'
    return b'input'
def apply(*args):
    if mode == 'patch':
        raise ValueError('secret projected hash and input')
    return {name: b'partial' for name in check.NAMES}
with patch.object(check, 'read', side_effect=read), patch.object(check, 'apply', side_effect=apply), patch.object(check, 'PATCH_SHA256', check.sha(b'input')):
    sys.exit(check.main())
'''
        for optimized in (False, True):
            for mode in ('missing', 'drift', 'patch'):
                with self.subTest(optimized=optimized, mode=mode):
                    report = self.run_cli(optimized, '-c', script, mode)
                    self.assert_failure(report)
                    self.assertNotIn('secret', json.dumps(report))


if __name__ == '__main__':
    unittest.main()
