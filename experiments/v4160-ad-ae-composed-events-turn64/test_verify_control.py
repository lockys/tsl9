import contextlib
import io
import json
import subprocess
import sys
import unittest
from unittest import mock

import verify_control as v


class ControlTests(unittest.TestCase):
    def test_all_actual_fields(self):
        data = v.BIN.read_bytes()
        self.assertEqual(len(v.EXPECTED), 16)
        for pc, expected in v.EXPECTED.items():
            with self.subTest(pc=hex(pc)):
                v.check_one(data, pc, expected)

    def test_direct_field_mutations(self):
        data = v.BIN.read_bytes()
        for pc, expected in v.EXPECTED.items():
            bits = (2, 7, 12, 15, 20, 25, 31) if expected[0] in ('beq', 'bne') else ((2, 7, 12, 21, 31) if expected[0] == 'jal' else (2, 7, 10, 12, 13))
            for bit in bits:
                with self.subTest(pc=hex(pc), bit=bit):
                    changed = bytearray(data)
                    changed[pc - v.BASE + bit // 8] ^= 1 << (bit % 8)
                    with self.assertRaises(ValueError):
                        v.check_one(changed, pc, expected)

    def invoke(self, args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = v.main(args)
        return code, json.loads(output.getvalue())

    def test_success_and_argument_failure_snapshots(self):
        code, result = self.invoke([])
        self.assertEqual(code, 1)
        self.assertFalse(result['passed'])
        self.assertTrue(result['local_checks_passed'])
        self.assertEqual(result['input_before'], result['input_after'])
        code, result = self.invoke(['unexpected'])
        self.assertEqual(code, 1)
        self.assertFalse(result['passed'])
        self.assertFalse(result['local_checks_passed'])
        self.assertEqual(result['input_before'], result['input_after'])

    def test_cli_fail_closed(self):
        for flags in ([], ['-O']):
            for args in ([], ['unexpected']):
                with self.subTest(flags=flags, args=args):
                    proc = subprocess.run([sys.executable, *flags, v.__file__, *args], capture_output=True, text=True, check=False)
                    self.assertEqual(proc.returncode, 1, proc.stderr)
                    result = json.loads(proc.stdout)
                    self.assertFalse(result['passed'])
                    self.assertEqual(result['local_checks_passed'], not args)
                    self.assertEqual(result['input_before'], result['input_after'])

    def test_missing_and_changed_input_fail_closed(self):
        with mock.patch.object(v, 'BIN', v.BIN.with_name('missing.bin')):
            code, result = self.invoke([])
        self.assertEqual(code, 1)
        self.assertFalse(result['passed'])
        self.assertFalse(result['local_checks_passed'])
        self.assertIn('error', result['input_before'])
        self.assertIn('error', result['input_after'])
        before = {'sha256': 'a'}
        after = {'sha256': 'b'}
        with mock.patch.object(v, 'snapshot', side_effect=[before, after]):
            code, result = self.invoke([])
        self.assertEqual(code, 1)
        self.assertFalse(result['passed'])
        self.assertFalse(result['local_checks_passed'])
        self.assertFalse(result['checks']['inputs_unchanged'])

    def test_truncation_and_unsupported(self):
        for raw in (b'', b'\x03\x00', b'\x00\x00', b'\x00\x00\x00'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                v.decode(raw, 0)


if __name__ == '__main__':
    unittest.main()
