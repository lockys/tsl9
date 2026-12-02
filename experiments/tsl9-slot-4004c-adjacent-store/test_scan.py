import hashlib
import unittest
import scan


def lui(reg, upper=0x40000):
    return (upper | (reg << 7) | 0x37).to_bytes(4, 'little')


def st(reg, imm, funct=2):
    imm &= 0xfff
    return (((imm >> 5) << 25) | (1 << 20) | (reg << 15) | (funct << 12)
            | ((imm & 31) << 7) | 0x23).to_bytes(4, 'little')


class Tests(unittest.TestCase):
    def test_standard_overlaps(self):
        for imm, funct in [(76, 0), (79, 0), (75, 1), (73, 2), (79, 2)]:
            with self.subTest(imm=imm, funct=funct):
                self.assertEqual(len(scan.scan(lui(5) + st(5, imm, funct), 0)), 1)
        for imm, funct in [(75, 0), (80, 0), (74, 1), (72, 2)]:
            self.assertEqual(scan.scan(lui(5) + st(5, imm, funct), 0), [])

    def test_compressed_and_sign(self):
        # C.SW x8, 76(x8): bits imm[6|5:3|2] = 1|001|1
        csw = (0xc000 | (1 << 5) | (1 << 10) | (1 << 6)).to_bytes(2, 'little')
        self.assertEqual(scan.scan(lui(8) + csw, 0)[0]['address'], '0x4004c')
        self.assertEqual(scan.scan(lui(5, 0x41000) + st(5, -4020), 0), [])  # out-of-range immediate wraps
        self.assertEqual(scan.scan(lui(5, 0x41000) + st(5, -2048), 0), [])

    def test_rejections_and_pin(self):
        pair = lui(5) + st(5, 76)
        self.assertEqual(len(scan.scan(pair, 0)), 1)
        self.assertEqual(scan.scan(lui(5) + st(6, 76), 0), [])
        self.assertEqual(scan.scan(lui(0) + st(0, 76), 0), [])
        self.assertEqual(scan.scan(lui(5) + b'\x01\x00' + st(5, 76), 0), [])
        self.assertEqual(scan.scan(pair[:-1], 0), [])
        digest = hashlib.sha256(pair).hexdigest()
        self.assertEqual(len(scan.audit(pair, 0, digest)['candidates']), 1)
        with self.assertRaises(ValueError):
            scan.audit(pair[:-1], 0, digest)
        with self.assertRaises(ValueError):
            scan.audit(pair + b'\0', 0, digest)


if __name__ == '__main__':
    unittest.main()
