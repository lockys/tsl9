import contextlib
import io
import json
import unittest
from unittest.mock import patch
import check


class Checks(unittest.TestCase):
    def report(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = check.main()
        return code, json.loads(out.getvalue())

    def test_normal(self):
        code, report = self.report()
        self.assertEqual(code, 1)
        self.assertTrue(report['local_checks'])
        self.assertFalse(report['passed'])
        self.assertEqual(report['negatives']['decoder_bit_mutations'], 352)
        self.assertEqual(report['snapshot_pre'], report['snapshot_post'])

    def test_failure_still_snapshots_every_input(self):
        with patch.object(check, 'run_checks', side_effect=ValueError('injected')), patch.object(check, 'snapshot', wraps=check.snapshot) as snap:
            code, report = self.report()
        self.assertEqual(snap.call_count, 2)
        self.assertEqual(set(report['snapshot_post']), set(check.FILES))
        self.assertEqual(code, 1)
        self.assertFalse(report['local_checks'])
        self.assertFalse(report['passed'])

    def test_guards_are_exercised(self):
        with patch.object(check, 'candidate_guard', return_value=None):
            code, report = self.report()
        self.assertEqual(code, 1)
        self.assertFalse(report['local_checks'])
        with patch.object(check, 'decode', return_value=('unchanged',)):
            code, report = self.report()
        self.assertFalse(report['local_checks'])

    def test_pre_failure_still_snapshots(self):
        good, errors = check.snapshot()
        bad = dict(good)
        bad[check.BIN] = None
        with patch.object(check, 'snapshot', side_effect=[(bad, {check.BIN: 'missing'}), (good, errors)]) as snap:
            code, report = self.report()
        self.assertEqual(snap.call_count, 2)
        self.assertFalse(report['local_checks'])
        self.assertEqual(code, 1)


if __name__ == '__main__':
    unittest.main()
