import hashlib
import unittest
from unittest.mock import patch

import store_pair_scan as s


def auipc(rd, upper):
    return (upper & 0xfffff000) | (rd << 7) | 0x17


def store(rs1, rs2, imm, funct3):
    imm &= 0xfff
    return ((imm >> 5) << 25) | (rs2 << 20) | (rs1 << 15) | (funct3 << 12) | ((imm & 31) << 7) | 0x23


def pair(a, b):
    return a.to_bytes(4, 'little') + b.to_bytes(4, 'little')


class ScanTests(unittest.TestCase):
    def test_store_types_and_signed_immediates(self):
        for f, imm, address in [(0, -281, 0x2000bee7), (1, -266, 0x2000bef6), (2, -267, 0x2000bef5)]:
            with self.subTest(f=f):
                hits = s.scan(pair(auipc(5, 0x2000c000), store(5, 7, imm, f)), base=0)
                self.assertEqual(len(hits), 1)
                self.assertEqual((hits[0][6], hits[0][7], hits[0][8]), (imm, address, 1 << f))
        # Most negative and most positive S immediates, including split fields.
        for imm in (-2048, 2047):
            h = s.scan(pair(auipc(3, 0), store(3, 1, imm, 0)), base=0x1000, targets=((0, 0x2000),))
            self.assertEqual(h[0][6:8], (imm, 0x1000 + imm))

    def test_overlap_and_modular_wrap(self):
        h = s.scan(pair(auipc(1, 0), store(1, 0, -1, 2)), base=0, targets=((0, 1), (0xffffffff, 0x100000000)))
        self.assertEqual(h[0][9], ((0xffffffff, 0x100000000), (0, 3)))
        self.assertEqual(h[0][10], ((0xffffffff, 0x100000000), (0, 1)))
        self.assertEqual(s.scan(pair(auipc(1, 0), store(1, 0, 0, 1)), base=0, targets=((2, 3),)), [])
        h = s.scan(pair(auipc(1, 0x1000), store(1, 0, 0, 0)), base=0xfffff000, targets=((0, 1),))
        self.assertEqual(h[0][7], 0)

    def test_rejections_and_boundaries(self):
        a = auipc(5, 0x2000c000)
        good = store(5, 1, -281, 0)
        for data in (pair(a, store(6, 1, -281, 0)), pair(auipc(0, 0x2000c000), store(0, 1, -281, 0)), pair(a, store(5, 1, -281, 3)), pair(a ^ 1, good), pair(a, good ^ 1), pair(a, good)[:-1], a.to_bytes(4, 'little') + b'\x01\x00' + good.to_bytes(4, 'little')):
            self.assertEqual(s.scan(data, base=0), [])
        # Every halfword offset, including a pair that may merely be data.
        h = s.scan(b'\x00\x00' + pair(auipc(5, 0x2000c000), store(5, 1, -283, 0)), base=0)
        self.assertEqual([x[0] for x in h], [2])

    def test_target_end_excluded(self):
        # A store beginning exactly at the exclusive endpoint is not a hit.
        at_end = pair(auipc(5, 0x2000c000), store(5, 1, -264, 1))
        self.assertEqual(s.scan(at_end, base=0), [])
        # A store straddling the endpoint overlaps only the preceding byte.
        straddling = pair(auipc(5, 0x2000c000), store(5, 1, -265, 1))
        self.assertEqual(s.scan(straddling, base=0)[0][10], ((0x2000bef7, 0x2000bef8),))

    def test_pin_rejects_changed_binary(self):
        data = s.BIN.read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), s.SHA)
        with patch.object(s, 'SHA', '0' * 64):
            with self.assertRaises(ValueError):
                s.inspect()
        with patch.object(s, 'BIN') as b:
            b.read_bytes.return_value = data[:-1]
            with self.assertRaises(ValueError):
                s.inspect()


if __name__ == '__main__':
    unittest.main()
