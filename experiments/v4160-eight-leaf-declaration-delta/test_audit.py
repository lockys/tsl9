#!/usr/bin/env python3
import importlib.util
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('audit', HERE / 'audit.py')
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)

class DeclarationTest(unittest.TestCase):
    def setUp(self):
        self.data = [p.read_bytes() for p in (a.BASE, a.DERIVED, a.LEAF, a.SPLIT, a.PURE)]

    def test_observation(self):
        self.assertTrue(a.check(*self.data))
        p = subprocess.run([sys.executable, *(['-O'] if sys.flags.optimize else []), '-B', str(HERE / 'audit.py')], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)
        self.assertIn('"declaration_delta_passed": true', p.stdout)
        self.assertIn('"passed": false', p.stdout)

    def test_mutations(self):
        for replacement in (b'ENTRY int wrong_10408(void);', b'ENTRY void tsl9_state_leaf_entry_10408(void);',
                            b'static int tsl9_state_leaf_entry_10408(void);', b'', a.NEW + b'\n' + a.NEW):
            with self.subTest(replacement=replacement):
                d = self.data.copy()
                d[1] = d[1].replace(a.NEW, replacement)
                with self.assertRaisesRegex(ValueError, 'declaration identity/uniqueness'):
                    a.check(*d)
        for i, label in ((2, 'leaf hash'), (3, 'split hash'), (4, 'pure hash')):
            with self.subTest(label=label):
                d = self.data.copy(); d[i] += b'\n'
                with self.assertRaisesRegex(ValueError, label): a.check(*d)
        d = self.data.copy(); d[1] += b'\n'
        with self.assertRaisesRegex(ValueError, 'source transformation'): a.check(*d)

if __name__ == '__main__':
    unittest.main()
