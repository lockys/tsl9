import contextlib
import io
import json
import subprocess
import sys
import unittest
from unittest import mock

import probe


class ProbeTests(unittest.TestCase):
    def invoke(self, args=()):
        output = io.StringIO()
        with mock.patch.object(sys, 'argv', ['probe.py', *args]), contextlib.redirect_stdout(output):
            status = probe.main()
        return status, json.loads(output.getvalue())

    def test_normal_cli(self):
        flags = ['-B'] + (['-O'] if sys.flags.optimize else [])
        result = subprocess.run([sys.executable, *flags, probe.__file__], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        out = json.loads(result.stdout)
        self.assertIs(out['passed'], False)
        self.assertIs(out['bounded_passed'], True)

    def test_wrong_pinned_bin_normal_invocation(self):
        pins = dict(probe.PINS, **{probe.BIN: '0' * 64})
        with mock.patch.object(probe, 'PINS', pins), mock.patch.object(probe, 'snapshot', wraps=probe.snapshot) as snapshots:
            status, out = self.invoke()
        self.assertEqual(snapshots.call_count, 2)
        self.assertEqual(status, 1)
        self.assertEqual(out, {'passed': False, 'bounded_passed': False, 'error': 'input snapshot failed or inputs changed'})

    def test_unexpected_error_still_takes_post_snapshot(self):
        with mock.patch.object(probe, 'snapshot', wraps=probe.snapshot) as snapshots, mock.patch.object(probe, 'listing', side_effect=RuntimeError('secret')):
            status, out = self.invoke()
        self.assertEqual(snapshots.call_count, 2)
        self.assertEqual(status, 1)
        self.assertEqual(out, {'passed': False, 'bounded_passed': False, 'error': 'analysis or input snapshot failed'})

    def test_post_snapshot_failure_discards_evidence(self):
        data = probe.snapshot()
        with mock.patch.object(probe, 'snapshot', side_effect=[data, RuntimeError('secret')]):
            status, out = self.invoke()
        self.assertEqual(status, 1)
        self.assertEqual(out, {'passed': False, 'bounded_passed': False, 'error': 'input snapshot failed or inputs changed'})

    def test_unsupported_argument(self):
        with mock.patch.object(probe, 'snapshot') as snapshots:
            status, out = self.invoke(['--rejcet=secret'])
        snapshots.assert_not_called()
        self.assertEqual(status, 1)
        self.assertEqual(out, {'passed': False, 'bounded_passed': False, 'error': 'unsupported arguments'})
        flags = ['-B'] + (['-O'] if sys.flags.optimize else [])
        result = subprocess.run([sys.executable, *flags, probe.__file__, '--rejcet=secret'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout), out)


if __name__ == '__main__':
    unittest.main()
