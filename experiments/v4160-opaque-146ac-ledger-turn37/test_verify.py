import contextlib
import io
import json
import unittest
from unittest.mock import patch

import verify


class ReportTests(unittest.TestCase):
    def run_case(self, before, after, decode_failure=False):
        calls = []
        window = b''.join(raw.to_bytes(2 if raw <= 0xffff else 4, 'little')
                          for _, raw, *_ in verify.EXPECTED)
        if decode_failure:
            window = b'\x00\x00' + window[2:]
        binary = b'\x00' * (0x146ac - verify.BASE) + window
        values = {verify.BIN: binary, verify.SOURCE: b'source'}

        def snapshot(path, digest, size=None):
            phase = sum(p == path for p in calls)
            calls.append(path)
            state = (before if phase == 0 else after).get(path, 'ok')
            if state == 'missing':
                raise FileNotFoundError('private path')
            if state == 'drift':
                raise ValueError('private digest')
            return values[path]

        output = io.StringIO()
        with patch.object(verify, 'snapshot', side_effect=snapshot), \
             patch.object(verify, 'check_source'), \
             patch.object(verify, 'negatives'), contextlib.redirect_stdout(output):
            result = verify.cli()
        self.assertEqual(result, 1)
        self.assertEqual(calls, [verify.BIN, verify.SOURCE, verify.BIN, verify.SOURCE])
        return json.loads(output.getvalue())

    def test_success_and_actual_decode_failure(self):
        report = self.run_case({}, {})
        self.assertEqual(report['live_in'], ['a0', 'sp', '32-bit [sp+68]'])
        self.assertIs(report['passed'], False)
        self.assertIs(report['static_checks_passed'], True)
        self.assertEqual(self.run_case({}, {}, True), self.failure())

    @staticmethod
    def failure():
        return {'passed': False, 'static_checks_passed': False,
                'error': 'static verification failed'}

    def test_independent_missing_and_drift_in_both_phases(self):
        for path in (verify.BIN, verify.SOURCE):
            for state in ('missing', 'drift'):
                for phase in (0, 1):
                    with self.subTest(path=path, state=state, phase=phase):
                        phases = [{}, {}]
                        phases[phase][path] = state
                        self.assertEqual(self.run_case(*phases), self.failure())

    def test_decode_failure_and_final_snapshot_failures(self):
        for path in (verify.BIN, verify.SOURCE):
            for state in ('missing', 'drift'):
                with self.subTest(path=path, state=state):
                    self.assertEqual(self.run_case({}, {path: state}, True), self.failure())

    def test_both_missing_or_drift(self):
        for state in ('missing', 'drift'):
            for phase in (0, 1):
                with self.subTest(state=state, phase=phase):
                    phases = [{}, {}]
                    phases[phase] = {verify.BIN: state, verify.SOURCE: state}
                    self.assertEqual(self.run_case(*phases), self.failure())


if __name__ == '__main__':
    unittest.main()
