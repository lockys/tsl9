import hashlib
import unittest
import scan


def lui(reg):
    return (0x40000 | reg << 7 | 0x37).to_bytes(4, 'little')


def addi(rd, rs=0):
    return (rs << 15 | rd << 7 | 0x13).to_bytes(4, 'little')


def sw(reg, imm=76):
    return (((imm >> 5) << 25) | (1 << 20) | (reg << 15) | (2 << 12)
            | ((imm & 31) << 7) | 0x23).to_bytes(4, 'little')


class Tests(unittest.TestCase):
    def test_bounded_mixed_gap(self):
        nop = b'\x01\x00'
        gaps = [b'', nop, addi(6, 5), nop + addi(6, 5) + nop]
        for gap in gaps:
            with self.subTest(gap=gap.hex()):
                found = scan.scan(lui(5) + gap + sw(5), 0x1000)
                self.assertEqual(len(found), 1)
                self.assertEqual(found[0]['store'], hex(0x1004 + len(gap)))
        self.assertEqual(scan.scan(lui(5) + nop * 4 + sw(5), 0), [])

    def test_barriers(self):
        # Base clobber, branch, jump/call, load, store, unknown compressed, truncated.
        for gap in [addi(5), bytes.fromhex('63000000'), bytes.fromhex('ef000000'),
                    bytes.fromhex('03230000'), sw(6), bytes.fromhex('0280'), b'\x13\x00']:
            with self.subTest(gap=gap.hex()):
                self.assertEqual(scan.scan(lui(5) + gap + sw(5), 0), [])
        self.assertEqual(scan.scan(lui(5) + addi(6) + sw(6), 0), [])
        self.assertEqual(scan.scan(lui(5) + addi(6) + sw(5, 80), 0), [])
        self.assertEqual(scan.scan(lui(5) + addi(6) + sw(5)[:-1], 0), [])

    def test_compressed_store_and_hash(self):
        csw = (0xc000 | (1 << 5) | (1 << 10) | (1 << 6)).to_bytes(2, 'little')
        data = lui(8) + b'\x01\x00' + csw
        self.assertEqual(scan.scan(data, 0)[0]['address'], '0x4004c')
        self.assertEqual(len(scan.audit(data, 0, hashlib.sha256(data).hexdigest())['candidates']), 1)
        with self.assertRaises(ValueError):
            scan.audit(data, 0, '0' * 64)


if __name__ == '__main__':
    unittest.main()
