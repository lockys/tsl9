#!/usr/bin/env python3
"""Checks that candidate-tail perturbations are observable or rejected."""
import importlib.util
import json
import os
from pathlib import Path
import unittest

p = Path(__file__).with_name('tx_finish_comparison.py')
s = importlib.util.spec_from_file_location('finish', p)
f = importlib.util.module_from_spec(s)
s.loader.exec_module(f)


class FinishTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (Path(os.environ['TEMP']) / 'tsl9-10408-byte-diff.json').read_bytes()
        receipt = json.loads(raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8'))
        cls.orig, cls.cand, _ = f.m.construct(f.m.BIN.read_bytes(), receipt)

    def test_tail_order_and_target(self):
        r, mem = f.make_case(0)
        result = f.run(self.orig, r, mem, False)
        self.assertEqual(result, f.run(self.cand, r, mem, True))
        self.assertEqual([e[0] for e in result[3]], ['write','read','read','read','read','write','write','read','read','read'])
        self.assertEqual(result[0] & 1, 0)

    def test_mutations_rejected_or_different(self):
        r, mem = f.make_case(0)
        expected = f.run(self.orig, r, mem, False)
        for addr, bit in ((0x8b30, 4), (0x8b38, 1), (0x8b40, 4), (0x8b4c, 0x80), (0x8b54, 4), (0x8b64, 8), (0x8b6a, 4)):
            mutant = bytearray(self.cand)
            mutant[addr-f.m.START] ^= bit
            with self.subTest(address=hex(addr)):
                try:
                    result = f.run(mutant, r, mem, True)
                except (ValueError, KeyError):
                    continue
                self.assertNotEqual(result, expected)


if __name__ == '__main__':
    unittest.main()
