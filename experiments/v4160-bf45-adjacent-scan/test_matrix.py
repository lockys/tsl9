"""Bounded synthetic immediate and base-register coverage for the raw scanner."""
import unittest

from scan import scan
from test_scan import pair


class MatrixTests(unittest.TestCase):
    def test_all_12bit_immediates_for_byte_accesses(self):
        for opcode in (3, 0x23):
            for encoded in range(4096):
                immediate = encoded if encoded < 2048 else encoded - 4096
                address = (0x10000 + immediate) & 0xffffffff
                hits = list(scan(pair(imm=encoded, opcode=opcode), base=0x10000, target=address))
                self.assertEqual([(h[5], h[6]) for h in hits], [(immediate, address)])

    def test_all_load_base_register_pairs(self):
        for rd in range(32):
            for rs1 in range(32):
                hits = list(scan(pair(rd=rd, rs1=rs1), base=0x1000, target=0x1000))
                self.assertEqual([hit[4] for hit in hits], [rd] if rd != 0 and rd == rs1 else [])

    def test_all_store_base_register_pairs(self):
        for rd in range(32):
            for rs1 in range(32):
                hits = list(scan(pair(rd=rd, rs1=rs1, opcode=0x23), base=0x1000, target=0x1000))
                self.assertEqual([hit[4] for hit in hits], [rd] if rd != 0 and rd == rs1 else [])

    def test_store_data_register_does_not_change_address(self):
        for funct3, name, width in ((0, 'sb', 1), (1, 'sh', 2), (2, 'sw', 4)):
            for rs2 in range(32):
                with self.subTest(funct3=funct3, rs2=rs2):
                    data = bytearray(pair(rd=7, rs1=7, opcode=0x23, imm=-11, funct3=funct3))
                    access = (int.from_bytes(data[4:8], 'little') & ~(31 << 20)) | (rs2 << 20)
                    data[4:8] = access.to_bytes(4, 'little')
                    for delta in range(width):
                        hits = list(scan(data, base=0x1000, target=0xff5 + delta))
                        self.assertEqual([(h[3], h[4], h[5], h[6], h[7]) for h in hits],
                                         [(name, 7, -11, 0xff5, width)])
                    for target in (0xff4, 0xff5 + width):
                        self.assertEqual(list(scan(data, base=0x1000, target=target)), [])


if __name__ == '__main__':
    unittest.main()
