import hashlib
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('tx_attribution', Path(__file__).resolve().parents[1] / 'scripts/attribute-tx-window.py')
tx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tx)


def digest(b):
    return hashlib.sha256(b).hexdigest()


class AttributionTests(unittest.TestCase):
    def setUp(self):
        self.ref = bytes(tx.HI-tx.LO)
        c = bytearray(self.ref)
        for lo, hi in tx.RANGES:
            for address in range(lo, hi):
                c[address-tx.LO] = 1
        self.candidate = bytes(c)
        self.hashes = (digest(self.ref), digest(self.candidate))

    def test_complete(self):
        result = tx.attribute(self.ref, self.candidate, *self.hashes)
        self.assertEqual(len(result['bytes']), 93)
        self.assertEqual(len({row['address'] for row in result['bytes']}), 93)
        self.assertFalse(result['behavior_equivalence_proved'])

    def test_mutations_rejected_even_when_difference_set_unchanged(self):
        for which in (0, 1):
            values = [bytearray(self.ref), bytearray(self.candidate)]
            values[which][0x8a7f-tx.LO] ^= 2
            with self.assertRaisesRegex(ValueError, 'digest'):
                tx.attribute(*map(bytes, values), *self.hashes)

    def test_missing_and_extra_differences_rejected_with_new_hash(self):
        for offset in (0x8a7f-tx.LO, 0):
            changed = bytearray(self.candidate)
            changed[offset] ^= 1
            with self.assertRaisesRegex(ValueError, 'difference set'):
                tx.attribute(self.ref, bytes(changed), digest(self.ref), digest(changed))

    def test_uncovered_attribution_rejected(self):
        old = tx.AREAS
        try:
            tx.AREAS = ()
            with self.assertRaisesRegex(ValueError, 'attribution'):
                tx.attribute(self.ref, self.candidate, *self.hashes)
        finally:
            tx.AREAS = old

    def test_short_window_rejected(self):
        with self.assertRaisesRegex(ValueError, 'length'):
            tx.attribute(self.ref[:-1], self.candidate, *self.hashes)


if __name__ == '__main__':
    unittest.main()
