"""Bounded static check of one V1.31 candidate table entry, not target execution."""
import importlib.util
from pathlib import Path
import struct
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('resident_audit', ROOT / 'scripts/audit-resident-candidates.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)

ENTRY = 0x40038
TARGET = 0x433a8
PREFIX = bytes.fromhex('411126c2b747024006c622c483a4c720')


def inspect(memory):
    target, = struct.unpack('<I', audit.read(memory, ENTRY, 4))
    if target != TARGET:
        raise ValueError('candidate table entry changed')
    if audit.read(memory, target, len(PREFIX)) != PREFIX:
        raise ValueError('candidate entry prefix changed')
    return target


class CandidateSlotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path, pin = audit.MAPS['v131']
        cls.memory = audit.load(audit.BASE / path, pin)

    def test_fixed_candidate_entry(self):
        self.assertEqual(inspect(self.memory), TARGET)

    def test_mutations_and_missing_bytes_rejected(self):
        for address in (ENTRY, ENTRY + 3, TARGET, TARGET + len(PREFIX) - 1):
            with self.subTest(address=hex(address)):
                changed = self.memory.copy()
                changed[address] ^= 1
                with self.assertRaises(ValueError):
                    inspect(changed)
                del changed[address]
                with self.assertRaisesRegex(ValueError, 'unrecorded'):
                    inspect(changed)


if __name__ == '__main__':
    unittest.main()
