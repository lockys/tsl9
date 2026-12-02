import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('local_proof', Path(__file__).with_name('proof.py'))
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)

class ProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = p.IMAGE.read_bytes()

    def test_identity_and_fields(self):
        self.assertIn('byte 1', p.check(self.image))
        bad = bytearray(self.image)
        bad[0] ^= 1
        with self.assertRaises(ValueError):
            p.check(bad)
        self.assertIn('byte 1', p.check(bad, identity=False))

    def test_each_selected_instruction_bit(self):
        for address, expected in p.WINDOWS.items():
            for offset in range(len(expected)):
                for bit in range(8):
                    bad = bytearray(self.image)
                    bad[address - p.BASE + offset] ^= 1 << bit
                    with self.subTest(address=hex(address + offset), bit=bit):
                        with self.assertRaises(ValueError):
                            p.check(bad, identity=False)

    def test_decoder_rejects_non_branch(self):
        with self.assertRaises(ValueError): p.branch(0, 0)
        with self.assertRaises(ValueError): p.compressed_branch(0, 0)

if __name__ == '__main__':
    unittest.main()
