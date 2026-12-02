import runpy
import unittest

m = runpy.run_path('scripts/check-rf-3538-api-alias.py')

class RfAliasTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = m['IMAGE'].read_bytes()
        cls.header = m['HEADER'].read_bytes()

    def test_pinned_witness(self):
        self.assertTrue(m['verify'](self.image, self.header)['conditional_alias_only'])

    def test_mutated_inputs_rejected(self):
        for offset in (0x64d22 - 0x40000, 0x64e10 - 0x40000,
                       0x64ee0 - 0x40000, 0):
            mutated = bytearray(self.image)
            mutated[offset] ^= 1
            with self.assertRaises(ValueError):
                m['verify'](mutated, self.header)
        with self.assertRaises(ValueError):
            m['verify'](self.image[:-1], self.header)
        with self.assertRaises(ValueError):
            m['verify'](self.image, self.header + b' ')

    def test_conditional_overlap(self):
        hit = m['intersects']
        self.assertTrue(hit(0x20003538, 1))
        self.assertTrue(hit(0x20003535, 4))
        self.assertFalse(hit(0x20003534, 4))
        self.assertFalse(hit(0x2000353c, 4))
        self.assertFalse(hit(0x20003538, 0))
        with self.assertRaises(ValueError):
            hit(0xffffffff, 4)

if __name__ == '__main__':
    unittest.main()
