import unittest
import verify as v


class CarrierBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = v.IMAGE.read_bytes()

    def test_original(self):
        self.assertEqual(v.verify(self.image), {'pairs': [], 'literals': []})

    def test_mutations(self):
        # Local witness checks are exercised without relying on the digest.
        for address in (0x186ba, 0x186c6, 0x186ce, 0x186d2, 0x186d6, 0x186da, 0x1abe0, 0x1abff):
            with self.subTest(address=hex(address)):
                data = bytearray(self.image)
                data[address-v.BASE] ^= 1
                with self.assertRaises(ValueError):
                    v.verify(data, pin=False)
        data = bytearray(self.image)
        data[0] ^= 1
        with self.assertRaises(ValueError):
            v.verify(data)

    def test_synthetic_reference_candidates(self):
        data = bytearray(self.image)
        data[0:4] = v.START.to_bytes(4, 'little')
        self.assertEqual(v.scan(data)['literals'][0], {'pc': v.BASE, 'value': v.START})
        with self.assertRaises(ValueError):
            v.verify(data, pin=False)
        # LUI x5,0x1b; ADDI x5,x5,-1056 => 0x1abe0.
        data = bytearray(self.image)
        data[0:8] = bytes.fromhex('b7b20100938202be')
        self.assertEqual(v.scan(data)['pairs'][0]['target'], v.START)
        with self.assertRaises(ValueError):
            v.verify(data, pin=False)


if __name__ == '__main__':
    unittest.main()
