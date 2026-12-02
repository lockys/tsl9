import contextlib
import importlib.util
import io
import json
from pathlib import Path
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location('check', Path(__file__).with_name('check.py'))
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

class Tests(unittest.TestCase):
    def test_decoding_and_negatives(self):
        self.assertEqual(check.decode(check.PIN), check.EXPECTED)
        self.assertEqual(check.negatives(check.PIN, check.CANDIDATE.read_bytes()), (160, 160, 5))
        with self.assertRaises(ValueError):
            check.decode(check.PIN[:-1])

    def test_controls_are_live(self):
        with mock.patch.object(check, 'identity', return_value=None):
            with self.assertRaisesRegex(ValueError, 'identity negative accepted'):
                check.negatives(check.PIN, check.CANDIDATE.read_bytes())
        with mock.patch.object(check, 'decode', return_value=check.EXPECTED):
            with self.assertRaisesRegex(ValueError, 'decoder negative accepted'):
                check.negatives(check.PIN, check.CANDIDATE.read_bytes())
        with mock.patch.object(check, 'candidate_guard', return_value=None):
            with self.assertRaisesRegex(ValueError, 'candidate negative accepted'):
                check.negatives(check.PIN, check.CANDIDATE.read_bytes())

    def test_report_and_snapshot(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(check.main(), 1)
        report = json.loads(out.getvalue())
        self.assertTrue(report['local_checks'])
        self.assertFalse(report['passed'])
        self.assertEqual(report['snapshot_pre'], report['snapshot_post'])
        before, errors = check.snapshot()
        changed = dict(before)
        changed[next(iter(changed))] = 'drift'
        out = io.StringIO()
        with mock.patch.object(check, 'snapshot', side_effect=[(before, errors), (changed, {})]):
            with contextlib.redirect_stdout(out):
                self.assertEqual(check.main(), 1)
        report = json.loads(out.getvalue())
        self.assertFalse(report['local_checks'])
        self.assertIn('snapshot changed', report['error'])

    def test_failures_still_snapshot_all_inputs(self):
        expected, _ = check.snapshot()
        original_read = Path.read_bytes
        for failure in ('bin', 'candidate', 'decoder'):
            calls = {p: 0 for p in (check.BIN, check.SRC, check.CANDIDATE)}
            def read(path):
                if path in calls:
                    calls[path] += 1
                    if ((failure == 'bin' and path == check.BIN and calls[path] == 2) or
                        (failure == 'candidate' and path == check.CANDIDATE and calls[path] == 2)):
                        raise OSError('injected ' + failure)
                return original_read(path)
            out = io.StringIO()
            decoder = mock.patch.object(check, 'decode', side_effect=ValueError('injected decoder')) if failure == 'decoder' else contextlib.nullcontext()
            with self.subTest(failure=failure), mock.patch.object(Path, 'read_bytes', read), decoder, contextlib.redirect_stdout(out):
                self.assertEqual(check.main(), 1)
                report = json.loads(out.getvalue())
                self.assertFalse(report['local_checks'])
                self.assertFalse(report['passed'])
                self.assertIn('injected ' + failure, report['error'])
                self.assertEqual(report['snapshot_post'], expected)
                self.assertTrue(all(n >= 2 for n in calls.values()))

    def test_snapshot_read_failures_are_independent(self):
        original_read = Path.read_bytes
        calls = []
        def read(path):
            calls.append(path)
            if path == check.BIN:
                raise OSError('unreadable')
            return original_read(path)
        out = io.StringIO()
        with mock.patch.object(Path, 'read_bytes', read), contextlib.redirect_stdout(out):
            self.assertEqual(check.main(), 1)
        report = json.loads(out.getvalue())
        self.assertFalse(report['local_checks'])
        self.assertEqual(calls, [check.BIN, check.SRC, check.CANDIDATE] * 2)
        self.assertIsNone(report['snapshot_post'][str(check.BIN.relative_to(check.ROOT))])
        self.assertEqual(len(report['snapshot_errors_post']), 1)

if __name__ == '__main__':
    unittest.main()
