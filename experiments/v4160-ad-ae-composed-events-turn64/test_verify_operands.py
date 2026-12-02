import contextlib
import io
import json
import subprocess
import sys
import unittest
from unittest import mock

import verify_operands as v


class OperandTests(unittest.TestCase):
    def test_fields_and_direct_mutations(self):
        data = v.BIN.read_bytes()
        v.check_fields(data)
        v.negative_controls(data)
        for pc, expected in v.EXPECTED.items():
            with self.subTest(pc=hex(pc)):
                with self.assertRaises(ValueError):
                    v.check_one(data[:pc - v.BASE], pc, expected)

    def test_malformed_and_signed(self):
        for raw in (b'', b'\x01', b'\x01\x00\x00\x00', b'\x13\x00',
                    b'\x00\x00', b'\x1f\x00\x00\x00'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                v.decode(raw)
        self.assertEqual(v.decode(bytes.fromhex('130505e0')), ('addi', 10, 10, -512, 4))
        self.assertEqual(v.decode(bytes.fromhex('fd55')), ('c.li', 11, -1, 2))
        self.assertEqual(v.decode(bytes.fromhex('17050080')), ('auipc', 10, -2147483648, 4))

    def test_cli_normal_and_optimized(self):
        for flags in (['-B'], ['-B', '-O']):
            for args in ([], ['bad']):
                with self.subTest(flags=flags, args=args):
                    p = subprocess.run([sys.executable, *flags, str(v.Path(v.__file__)), *args],
                                       capture_output=True, text=True, check=False)
                    self.assertEqual(p.returncode, 1, p.stderr)
                    r = json.loads(p.stdout)
                    self.assertIs(r['passed'], False)
                    self.assertIs(r['local_checks_passed'], not args)
                    self.assertEqual(r['input_before'], r['input_after'])
                    self.assertIn('sha256', r['input_before'])

    def test_failures_snapshot_finally(self):
        for effect in (ValueError('decode failure'), OSError('unreadable')):
            out = io.StringIO()
            with mock.patch.object(v, 'check_fields', side_effect=effect), contextlib.redirect_stdout(out):
                self.assertEqual(v.main([]), 1)
            result = json.loads(out.getvalue())
            self.assertFalse(result['local_checks_passed'])
            self.assertEqual(result['input_before'], result['input_after'])
            self.assertIn(str(effect), result['errors'])
        with mock.patch.object(v, 'BIN', v.Path('missing-operand-test.bin')), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(v.main([]), 1)
            result = json.loads(out.getvalue())
            self.assertFalse(result['local_checks_passed'])
            self.assertIn('error', result['input_before'])
            self.assertIn('error', result['input_after'])
        with mock.patch.object(v, 'snapshot', side_effect=[{'sha256': 'a'}, {'sha256': 'b'}]), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(v.main([]), 1)
            self.assertFalse(json.loads(out.getvalue())['local_checks_passed'])


if __name__ == '__main__':
    unittest.main()
