import unittest
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location('proof', Path(__file__).with_name('proof.py'))
proof = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proof)

class ProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = proof.IMAGE.read_bytes()

    def test_identity_and_fields(self):
        self.assertTrue(proof.check(self.image))
        bad = bytearray(self.image)
        bad[0] ^= 1
        with self.assertRaises(ValueError): proof.check(bad)
        with self.assertRaises(ValueError): proof.check(self.image[:-1])
        with self.assertRaises(ValueError): proof.branch(0, 0)

    def test_every_window_bit(self):
        for pc, window in proof.WINDOWS.items():
            for offset in range(len(window)):
                for bit in range(8):
                    bad = bytearray(self.image)
                    bad[pc - proof.BASE + offset] ^= 1 << bit
                    with self.subTest(pc=pc, offset=offset, bit=bit):
                        with self.assertRaises(ValueError): proof.check(bad, identity=False)

    def test_predicate_boundaries(self):
        for s1 in range(256):
            for s0 in range(256):
                expected = s1 not in (1, 2) and s0 in (1, 2)
                self.assertEqual(proof.selected_path(s1, s0, 0, 0), expected)
        self.assertTrue(proof.selected_path(0xffffffff, 0x101, 0, 255))
        for beda in range(256):
            self.assertEqual(proof.selected_path(3, 1, beda, 0), beda == 0)
        for bed5 in range(256):
            self.assertEqual(proof.selected_path(3, 1, 0, bed5), bed5 != 2)
        for args in [(-1, 1, 0, 0), (3, 1, 256, 0), (3, 1, 0, -1)]:
            with self.assertRaises(ValueError): proof.selected_path(*args)

if __name__ == '__main__':
    unittest.main()
