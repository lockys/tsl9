import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('tx_call', Path(__file__).resolve().parents[1] / 'scripts/verify-tx-call-boundary.py')
tx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tx)


def branch(funct3, rs1, rs2, offset):
    imm = offset & 0x1fff
    return (((imm >> 12) << 31) | (((imm >> 5) & 63) << 25) |
            (rs2 << 20) | (rs1 << 15) | (funct3 << 12) |
            (((imm >> 1) & 15) << 8) | (((imm >> 11) & 1) << 7) | 0x63).to_bytes(4, 'little')


class BranchTests(unittest.TestCase):
    def test_offsets_and_wrap(self):
        r = [0] * 32
        for offset, pc, expected in [(4094, 0xfffffffe, 4092), (-4096, 2, 0xfffff002),
                                     (2, 100, 102), (-2, 100, 98)]:
            with self.subTest(offset=offset):
                self.assertEqual(tx.execute_branch(branch(0, 0, 0, offset), r, pc), expected)
        r[1] = 1
        self.assertEqual(tx.execute_branch(branch(0, 0, 1, -2), r, 0xfffffffe), 2)

    def test_comparisons_and_encoded_registers(self):
        r = [99] + [0] * 31
        r[7], r[29] = 0xffffffff, 1
        for funct3, taken in [(0, False), (1, True), (4, True), (5, False), (6, False), (7, True)]:
            with self.subTest(funct3=funct3):
                self.assertEqual(tx.execute_branch(branch(funct3, 7, 29, 10), r, 100), 110 if taken else 104)
        self.assertEqual(tx.execute_branch(branch(0, 0, 0, 10), r, 100), 110)
        r[29] = r[7]
        for funct3 in (0, 5, 7):
            self.assertEqual(tx.execute_branch(branch(funct3, 7, 29, 10), r, 100), 110)

    def test_invalid(self):
        for insn in (b'', b'\x63\x00\x00', branch(2, 1, 2, 2), branch(3, 1, 2, 2), b'\x13\x00\x00\x00'):
            with self.subTest(insn=insn), self.assertRaises(ValueError):
                tx.execute_branch(insn, [0] * 32, 0)


if __name__ == '__main__':
    unittest.main()
