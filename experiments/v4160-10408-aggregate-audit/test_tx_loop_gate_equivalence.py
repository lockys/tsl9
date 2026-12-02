#!/usr/bin/env python3
"""Mutation controls for the narrowly scoped TX loop gate model."""
import importlib.util
import json
from pathlib import Path
import unittest

path = Path(__file__).with_name('tx_loop_gate_equivalence.py')
spec = importlib.util.spec_from_file_location('loop_gate', path)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class GateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (Path.home() / 'AppData/Local/Temp/tsl9-10408-byte-diff.json').read_bytes()
        receipt = json.loads(raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8'))
        cls.original, cls.candidate, _ = gate.m.construct(gate.m.BIN.read_bytes(), receipt)

    def test_original_operands(self):
        self.assertEqual(gate.g.branch(self.original, 0x8b10), (6, 10, 8, 0x8b52))
        self.assertEqual(gate.g.branch(self.candidate, 0x8b10), (7, 10, 8, 0x8b2e))

    def test_mutated_fields_rejected(self):
        for where, bit in ((0x8b0a, 1), (0x8b10, 1), (0x8b11, 0x10), (0x8b12, 1), (0x8b13, 0x80)):
            mutant = bytearray(self.candidate)
            mutant[where - gate.m.START] ^= bit
            with self.subTest(where=hex(where), bit=bit), self.assertRaises(ValueError):
                gate.check(self.original, mutant)


if __name__ == '__main__':
    unittest.main()
