#!/usr/bin/env python3
"""Shared-state witness and negative controls for TX loop/tail composition."""
import importlib.util
import json
import os
from pathlib import Path
import unittest

p = Path(__file__).with_name('tx_copy_finish_composition.py')
s = importlib.util.spec_from_file_location('composed', p)
c = importlib.util.module_from_spec(s)
s.loader.exec_module(c)


class CompositionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (Path(os.environ['TEMP']) / 'tsl9-10408-byte-diff.json').read_bytes()
        receipt = json.loads(raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8'))
        cls.orig, cls.cand, _ = c.tail.m.construct(c.tail.m.BIN.read_bytes(), receipt)

    def test_checksum_aliases_resident_slot(self):
        target, regs, _, events = c.exercise(self.orig,self.cand,7,1,1)
        self.assertEqual(events[0][:3], ('write', 0x40050, 1))
        slot_read = next(e for e in events if e[:3] == ('read', 0x40050, 4))
        self.assertEqual(slot_read[3] & 255, events[0][3])
        self.assertEqual(target, slot_read[3] & ~1)
        self.assertEqual(regs[6], slot_read[3])

    def test_checksum_aliases_saved_ra(self):
        _, regs, _, events = c.exercise(self.orig,self.cand,7,-1,3)
        self.assertEqual(events[1][:3], ('read', events[0][1], 4))
        self.assertEqual(regs[1]&255, events[0][3])

    def test_tail_mutation_rejected(self):
        mutant = bytearray(self.cand)
        mutant[0x8b30-c.tail.m.START] ^= 4
        with self.assertRaises((ValueError, KeyError)):
            c.exercise(self.orig, mutant, 7, 0, 0)


if __name__ == '__main__':
    unittest.main()
