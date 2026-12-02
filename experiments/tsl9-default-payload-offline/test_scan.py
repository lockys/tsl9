import unittest
import scan


class TestScan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = scan.BIN.read_bytes()
        cls.payload = scan.PAYLOAD.read_bytes()

    def test_reference(self):
        result = scan.verify(self.original, self.payload)
        self.assertEqual(result['bytes_hex'], '31323334')
        self.assertEqual(result['adjacent_auipc_addi_candidates'], [['0x131aa', 11, 11]])

    def test_input_mutations_rejected(self):
        for pos in (0, scan.TARGET-scan.BASE, 0x131aa-scan.BASE):
            altered = bytearray(self.original)
            altered[pos] ^= 1
            with self.assertRaises(ValueError):
                scan.verify(bytes(altered), self.payload)
        with self.assertRaises(ValueError):
            scan.verify(self.original[:-1], self.payload)
        with self.assertRaises(ValueError):
            scan.verify(self.original, self.payload + b' ')

    def test_scan_operands_and_bounds(self):
        off = 0x131aa - scan.BASE
        for index, mask in ((0, 4), (4, 4), (5, 0x80), (6, 0x10)):
            altered = bytearray(self.original)
            altered[off + index] ^= mask
            self.assertNotIn((0x131aa, 11, 11), scan.scan(altered))
        self.assertEqual(scan.scan(b'\x17\x00'), [])


if __name__ == '__main__':
    unittest.main()
