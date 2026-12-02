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
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)

class Tests(unittest.TestCase):
    def run_main(self, args=()):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = v.main(list(args))
        return code, json.loads(out.getvalue())

    def test_success_and_bad_args(self):
        code, r = self.run_main()
        self.assertEqual(code, 1)
        self.assertFalse(r['passed'])
        self.assertTrue(r['local_checks_passed'], r['errors'])
        self.assertEqual(r['snapshots']['before'], r['snapshots']['after'])
        self.assertEqual(r['python_optimized'], bool(sys.flags.optimize))
        code, r = self.run_main(['bad'])
        self.assertEqual(code, 1)
        self.assertFalse(r['local_checks_passed'])
        self.assertEqual(r['snapshots']['before'], r['snapshots']['after'])

    def test_direct_mutations(self):
        data = v.BIN.read_bytes()
        v.instructions(data)
        for pc, _ in v.EXPECTED:
            altered = bytearray(data)
            altered[pc - 0x8000] ^= 4
            with self.subTest(pc=pc), self.assertRaises(ValueError):
                v.instructions(altered)
        c = v.C.read_bytes()
        v.guard(c)
        for old, new in v.MUTATIONS:
            self.assertEqual(c.count(old), 1)
            attack = c.replace(old, new, 1)
            with self.subTest(old=old), mock.patch.object(v, 'C_PIN', v.digest(attack)):
                v.candidate_pin(attack)
                with self.assertRaisesRegex(ValueError, 'structural mismatch'):
                    v.structural_guard(attack)
                with self.assertRaisesRegex(ValueError, 'structural mismatch'):
                    v.guard(attack)
        for splice in (b'/* *\\\n/ int injected; /* */\n', b'/* *\\\r\n/ int injected; /* */\r\n'):
            with self.subTest(splice=splice), self.assertRaisesRegex(ValueError, 'C line splice'):
                v.structural_guard(splice + c)
        v.structural_guard(b'/* harmless */\n' + c)
        with self.assertRaisesRegex(ValueError, 'content mismatch'):
            v.candidate_pin(b'/* harmless */\n' + c)

    def test_failure_snapshots(self):
        with mock.patch.object(v, 'instructions', side_effect=ValueError('failure')):
            code, r = self.run_main()
        self.assertEqual(code, 1)
        self.assertFalse(r['local_checks_passed'])
        self.assertIn('failure', r['errors'][0])
        self.assertEqual(r['snapshots']['before'], r['snapshots']['after'])

if __name__ == '__main__':
    unittest.main()
