import contextlib
import importlib.util
import io
import json
from pathlib import Path
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location('check', Path(__file__).with_name('check.py'))
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)

class Tests(unittest.TestCase):
    def test_decoder_and_negative_controls(self):
        self.assertEqual(c.decode(c.PIN), c.EXPECTED)
        self.assertEqual(c.addresses(c.decode(c.PIN)), (0x2000c794, 0x2000c796))
        self.assertEqual(c.negatives(c.PIN, c.CANDIDATE.read_bytes()), (176, 5))
        with mock.patch.object(c, 'decode', return_value=c.EXPECTED):
            with self.assertRaisesRegex(ValueError, 'decoder negative accepted'):
                c.negatives(c.PIN, c.CANDIDATE.read_bytes())
        with mock.patch.object(c, 'candidate_guard', return_value=None):
            with self.assertRaisesRegex(ValueError, 'candidate negative accepted'):
                c.negatives(c.PIN, c.CANDIDATE.read_bytes())

    def test_main_and_drift(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(c.main(), 1)
        report = json.loads(out.getvalue())
        self.assertTrue(report['local_checks'])
        self.assertFalse(report['passed'])
        self.assertEqual(report['snapshot_pre'], report['snapshot_post'])
        before, errors = c.snapshot()
        changed = dict(before)
        changed[next(iter(changed))] = 'drift'
        out = io.StringIO()
        with mock.patch.object(c, 'snapshot', side_effect=[(before, errors), (changed, {})]), contextlib.redirect_stdout(out):
            self.assertEqual(c.main(), 1)
        self.assertIn('snapshot changed', json.loads(out.getvalue())['error'])

    def test_failure_finally_snapshots_every_input(self):
        original = Path.read_bytes
        for failure in ('pre', 'bin', 'candidate', 'decode', 'post'):
            calls = {p: 0 for p in c.INPUTS}
            def read(path):
                if path in calls:
                    calls[path] += 1
                    n = calls[path]
                    if ((failure == 'pre' and path == c.BIN and n == 1) or
                        (failure == 'bin' and path == c.BIN and n == 2) or
                        (failure == 'candidate' and path == c.CANDIDATE and n == 2) or
                        (failure == 'post' and path == c.CANDIDATE and n == 3)):
                        raise OSError('injected')
                return original(path)
            decoder = mock.patch.object(c, 'decode', side_effect=ValueError('injected')) if failure == 'decode' else contextlib.nullcontext()
            out = io.StringIO()
            with self.subTest(failure=failure), mock.patch.object(Path, 'read_bytes', read), decoder, contextlib.redirect_stdout(out):
                self.assertEqual(c.main(), 1)
                report = json.loads(out.getvalue())
                self.assertFalse(report['local_checks'])
                self.assertFalse(report['passed'])
                self.assertEqual(len(report['snapshot_pre']), len(c.INPUTS))
                self.assertEqual(len(report['snapshot_post']), len(c.INPUTS))
                self.assertTrue(all(n >= 2 for n in calls.values()))

if __name__ == '__main__':
    unittest.main()
