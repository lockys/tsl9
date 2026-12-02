import unittest
from dataclasses import replace
import verify


class CompositionTests(unittest.TestCase):
    def test_image_and_mutation(self):
        data = verify.IMAGE.read_bytes()
        verify.check_image(data)
        changed = bytearray(data)
        changed[0xa158 - 0x8000] ^= 1
        with self.assertRaises(ValueError):
            verify.check_image(changed)
        with self.assertRaises(ValueError):
            verify.check_image(data[:-1])

    def test_witness_and_counter_boundaries(self):
        s = verify.State()
        r = verify.evaluate(s)
        self.assertEqual((r['status'], r['address'], r['width']), ('modeled read', 0x1ab50, 2))
        self.assertTrue(r['outside_eight_byte_window'])
        for n in range(4):
            r = verify.evaluate(replace(s, counter=n))
            self.assertEqual(r['address'], 0x1ab48 + 2*n)
            self.assertFalse(r['outside_eight_byte_window'])

    def test_guards(self):
        s = verify.State()
        self.assertEqual(verify.evaluate(replace(s, leaf_beea=0))['status'], 'outside modeled equal edge')
        self.assertEqual(verify.evaluate(replace(s, gp_aa=0, leaf_beea=0))['status'], 'exit at a1e8')
        self.assertEqual(verify.evaluate(replace(s, gp_aa=0, leaf_beea=0, gp_af=1))['status'], 'modeled read')
        for x in (0x7a8, 0x85c):
            self.assertEqual(verify.evaluate(replace(s, stack9=x >> 8, stack10=x & 255))['status'], 'range exit')
        for x in (0x7a9, 0x85b):
            self.assertEqual(verify.evaluate(replace(s, stack9=x >> 8, stack10=x & 255))['status'], 'modeled read')
        for v in (1, 2):
            self.assertEqual(verify.evaluate(replace(s, leaf_bed5=v))['status'], 'alternate selector')
        for field in ('indirect_returned', 'preserved_sp_gp', 'nonalias', 'stable_memory'):
            self.assertEqual(verify.evaluate(replace(s, **{field: False}))['status'], 'assumptions not established')
        with self.assertRaises(ValueError):
            verify.evaluate(replace(s, counter=256))


if __name__ == '__main__':
    unittest.main()
