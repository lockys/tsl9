#!/usr/bin/env python3
"""Counterexamples for the bounded TX decoder comparison."""
import importlib.util
import json
import os
from pathlib import Path
import unittest

p = Path(__file__).with_name('tx_copy_iteration_comparison.py')
s = importlib.util.spec_from_file_location('copy_iteration', p)
c = importlib.util.module_from_spec(s)
s.loader.exec_module(c)


class CopyIterationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (Path(os.environ['TEMP']) / 'tsl9-10408-byte-diff.json').read_bytes()
        receipt = json.loads(raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8'))
        cls.original, cls.candidate, _ = c.m.construct(c.m.BIN.read_bytes(), receipt)

    def test_overlap_order_and_boundary(self):
        r = [0]*32
        r[8], r[9], r[11], r[14], r[15] = 1, 0x1005, 0, 250, 0x1000
        mem = {0x1005: 9}
        a = c.step(self.original, r, mem, False)
        b = c.step(self.candidate, r, mem, True)
        self.assertEqual(a, b)
        self.assertEqual(a[3], [('read', 0x1005, 9), ('write', 0x1005, 9)])
        self.assertEqual(a[1][14], 3)
        r[8] = 0
        self.assertEqual(c.step(self.original, r, mem, False)[0], 'exit')
        self.assertEqual(c.step(self.candidate, r, mem, True)[0], 'exit')

    def test_mutated_candidate_changes_or_rejects(self):
        r = [0]*32
        r[8], r[9], r[11], r[14], r[15] = 1, 0x1000, 0, 7, 0x2000
        mem = {0x1000: 5, 0x2005: 42}
        expected = c.step(self.original, r, mem, False)
        for address, bit in ((0x8b10, 0x10), (0x8b18, 0x08), (0x8b20, 0x04), (0x8b24, 0x80), (0x8b2c, 0x04)):
            mutant = bytearray(self.candidate)
            mutant[address-c.m.START] ^= bit
            with self.subTest(address=hex(address)):
                try:
                    result = c.step(mutant, r, mem, True)
                except (ValueError, KeyError):
                    continue
                self.assertNotEqual(result, expected)


if __name__ == '__main__':
    unittest.main()
