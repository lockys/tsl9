import unittest
import check


class WitnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = check.IMAGE.read_bytes()

    def test_original(self):
        self.assertEqual(check.audit(self.data)['a2'], 4)
        self.assertEqual(check.WITNESSES[-2][0], 0x131b4)

    def test_each_witness_mutation(self):
        for pc, raw in check.WITNESSES:
            for offset in range(len(raw)):
                with self.subTest(pc=hex(pc), offset=offset):
                    altered = bytearray(self.data)
                    altered[pc - check.BASE + offset] ^= 1
                    with self.assertRaises(ValueError):
                        check.check_windows(altered)
                    with self.assertRaises(ValueError):
                        check.audit(altered)

    def test_truncated_and_outside_window(self):
        for altered in (self.data[:-1], bytes([self.data[0] ^ 1]) + self.data[1:]):
            with self.assertRaises(ValueError):
                check.audit(altered)


if __name__ == '__main__':
    unittest.main()
