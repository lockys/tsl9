"""In-memory regression tests; run with the indexed Python and -B."""
import contextlib
import io
import json
import sys
import unittest
from unittest.mock import patch

import check


class ReportTests(unittest.TestCase):
    def run_report(self, argv, drift=False, after_error=False):
        calls = {}

        def read(path):
            calls[path] = calls.get(path, 0) + 1
            if calls[path] == 2 and after_error:
                raise OSError('synthetic post-check error')
            return b'changed\n' if calls[path] == 2 and drift else b'original\n'

        output = io.StringIO()
        projections = {name: b'projected\n' for name in check.NAMES}
        with patch.object(sys, 'argv', argv), patch.object(check, 'read_bounded', side_effect=read), \
             patch.object(check, 'selftest', return_value=1), patch.object(check, 'apply', return_value=projections), \
             contextlib.redirect_stdout(output):
            status = check.main()
        return status, json.loads(output.getvalue())

    def test_success_commits(self):
        status, report = self.run_report(['check.py'])
        self.assertEqual(status, 0)
        self.assertTrue(report['passed'])
        self.assertTrue(report['local_apply'])
        self.assertIsNotNone(report['projected_sha256'])

    def test_failures_suppress_projections(self):
        for kwargs in ({'drift': True}, {'after_error': True}, {'argv': ['check.py', 'extra']}):
            args = {'argv': ['check.py'], **kwargs}
            with self.subTest(args=args):
                status, report = self.run_report(**args)
                self.assertEqual(status, 1)
                self.assertFalse(report['passed'])
                self.assertFalse(report['local_apply'])
                self.assertIsNone(report['projected_sha256'])
                self.assertTrue(report['errors'])

    def test_hunk_counts_and_header_like_content(self):
        base = {'x': b'-- a/\n'}
        good = b'--- a/x\n+++ b/x\n@@ -1 +1 @@\n--- a/\n+++ b/\n'
        self.assertEqual(check.apply(good, base)['x'], b'++ b/\n')
        for bad in (good + b'+extra\n', good[:-6], good.replace(b'-1 +1', b'-1,2 +1'),
                    good.replace(b'-1 +1', b'-1,no +1'), good + good):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                check.apply(bad, base)


if __name__ == '__main__':
    unittest.main()
