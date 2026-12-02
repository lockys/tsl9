import contextlib
import importlib.util
import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('verify', HERE / 'verify.py')
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)


class VerifyTests(unittest.TestCase):
    def run_main(self, args=()):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = verify.main(list(args))
        return code, json.loads(output.getvalue())

    def test_success(self):
        code, result = self.run_main()
        self.assertEqual(code, 1)
        self.assertFalse(result['passed'])
        self.assertTrue(result['local_checks_passed'], result['errors'])
        self.assertEqual(result['errors'], [])
        self.assertEqual(len(result['checks']), 3)
        self.assertEqual(result['snapshots']['before'], result['snapshots']['after'])
        self.assertFalse(any('error' in v for v in result['snapshots']['before'].values()))
        self.assertEqual(result['python_optimized'], bool(sys.flags.optimize))

    def test_unknown_args(self):
        code, result = self.run_main(['--unknown'])
        self.assertEqual(code, 1)
        self.assertFalse(result['passed'])
        self.assertFalse(result['local_checks_passed'])
        self.assertIn('unknown arguments', result['errors'][0])
        self.assertEqual(result['snapshots']['before'], result['snapshots']['after'])

    def test_mid_failure_and_changed_snapshot(self):
        snapshots = [{'input': {'size': 1}}, {'input': {'size': 2}}]
        with mock.patch.object(verify, 'snapshot', side_effect=snapshots), \
             mock.patch.object(verify, 'instructions', side_effect=ValueError('mid failure')):
            code, result = self.run_main()
        self.assertEqual(code, 1)
        self.assertFalse(result['passed'])
        self.assertFalse(result['local_checks_passed'])
        self.assertIn('ValueError: mid failure', result['errors'])
        self.assertIn('input snapshots changed', result['errors'])
        self.assertEqual(result['snapshots'], dict(before=snapshots[0], after=snapshots[1]))

    def test_guard_direct(self):
        c = verify.C.read_text(encoding='utf-8')
        verify.guard(c)
        for old, new in [('uint32_t a1', 'int32_t a1'),
                         ('phase2 == 1u', 'phase2 != 1u'),
                         ('call_return != 0u', 'call_return == 0u'),
                         ('0xff', '0x7f')]:
            with self.subTest(old=old):
                self.assertIn(old, c)
                with self.assertRaises(ValueError):
                    verify.guard(c.replace(old, new, 1))
        for newline in ('\n', '\r\n'):
            with self.subTest(newline=repr(newline)):
                # Before phase-2 splicing, naive comment stripping hides the injected declaration.
                attack = '/* *\\' + newline + '/ int injected; /* */\n' + c
                with self.assertRaisesRegex(ValueError, 'line splice'):
                    verify.guard(attack)
                with self.assertRaisesRegex(ValueError, 'line splice'):
                    verify.guard(c.replace('phase2 == 1u', 'phase2 == \\' + newline + '1u', 1))

    def test_instruction_mutations_direct(self):
        data = verify.BIN.read_bytes()
        verify.instructions(data)
        for pc, bit in ((0x140dc, 20), (0x140e0, 8), (0x140e4, 20),
                        (0x140e8, 8), (0x140ec, 20), (0x140f0, 2),
                        (0x140f2, 21), (0x140f6, 3)):
            with self.subTest(pc=hex(pc)):
                altered = bytearray(data)
                altered[pc - 0x8000 + bit // 8] ^= 1 << (bit % 8)
                with self.assertRaises(ValueError):
                    verify.instructions(altered)


if __name__ == '__main__':
    unittest.main()
