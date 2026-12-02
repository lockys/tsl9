import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import reference_40068 as ref


class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = ref.CARRIER.read_bytes()  # Missing carrier is a failure, not a skip.

    def test_original(self):
        got = ref.inspect(self.raw)
        self.assertEqual(got['slot'], 0x431ba)
        self.assertEqual(got['edges'], (0x431e4, 0x431f8, 0x431da, 0x431da))
        self.assertEqual(got['call'], (0x431f8, 0x431fc, 0x20000110))
        self.assertEqual(got['return'], 0x431e2)

    def test_mutations_rejected_by_identity_and_structure(self):
        # Slot, both branch encodings, two jumps, return, call, data access, fence.
        for pc in (0x40068, 0x431d2, 0x431ec, 0x431f6, 0x43206,
                   0x431e2, 0x431f8, 0x431fc, 0x431e4, 0x431ce):
            with self.subTest(pc=hex(pc)):
                altered = bytearray(self.raw)
                altered[pc - ref.BASE] ^= 1
                with self.assertRaisesRegex(ValueError, 'carrier identity'):
                    ref.inspect(altered)
                with self.assertRaises(ValueError):
                    ref._inspect_bytes(altered)

    def test_truncated_and_missing(self):
        with self.assertRaisesRegex(ValueError, 'carrier identity'):
            ref.inspect(self.raw[:-1])
        with self.assertRaisesRegex(ValueError, 'out of range'):
            ref._inspect_bytes(self.raw[:0x100])
        with TemporaryDirectory() as d:
            with self.assertRaises(FileNotFoundError):
                Path(d, 'missing.bin').read_bytes()


if __name__ == '__main__':
    unittest.main()
