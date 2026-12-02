import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('boundary_imm', Path(__file__).resolve().parents[1] / 'scripts/verify-tx-call-boundary.py')
tx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tx)


def encode(funct3, imm, rd=5, rs1=6):
    return ((imm << 20) | (rs1 << 15) | (funct3 << 12) | (rd << 7) | 0x13).to_bytes(4, 'little')


class ImmediateDecodeTests(unittest.TestCase):
    def test_signed_immediate_bounds(self):
        for funct3, imm, initial, expected in (
            (7, 0x7ff, 0xffffffff, 0x7ff), (7, 0x800, 0xffffffff, 0xfffff800),
            (4, 0xfff, 0x12345678, 0xedcba987), (4, 0x800, 0, 0xfffff800),
            (4, 0x7ff, 0, 0x7ff)):
            with self.subTest(funct3=funct3, imm=imm):
                regs = [0] * 32
                regs[6] = initial
                tx.execute_imm_logic_shift(encode(funct3, imm), regs)
                self.assertEqual(regs[5], expected)

    def test_shifts_and_zero_register(self):
        for funct3, upper, initial, shift, expected in (
            (1, 0, 0x80000001, 0, 0x80000001), (1, 0, 1, 31, 0x80000000),
            (5, 0, 0x80000001, 0, 0x80000001), (5, 0, 0x80000001, 31, 1),
            (5, 0x400, 0x80000001, 0, 0x80000001), (5, 0x400, 0x80000001, 31, 0xffffffff),
            (5, 0x400, 0x7fffffff, 31, 0)):
            with self.subTest(funct3=funct3, upper=upper, shift=shift):
                regs = [123] + [0] * 31
                regs[6] = initial
                tx.execute_imm_logic_shift(encode(funct3, upper | shift), regs)
                self.assertEqual((regs[0], regs[5]), (0, expected))
        regs = [123] + [0] * 31
        tx.execute_imm_logic_shift(encode(4, 0xfff, rs1=0), regs)
        self.assertEqual((regs[0], regs[5]), (0, 0xffffffff))
        tx.execute_imm_logic_shift(encode(1, 31, rd=0), regs)
        self.assertEqual(regs[0], 0)

    def test_reserved_and_other_encodings_do_not_mutate(self):
        for insn in (b'', b'\x13\x00\x00', b'\x13\x00\x00\x00\x00',
                     encode(1, 0x20), encode(1, 0x400), encode(5, 0x20),
                     encode(5, 0x420), encode(5, 0x800), encode(2, 0),
                     (0x000372b3).to_bytes(4, 'little')):
            regs = list(range(32))
            with self.subTest(insn=insn.hex()), self.assertRaises(ValueError):
                tx.execute_imm_logic_shift(insn, regs)
            self.assertEqual(regs, list(range(32)))


if __name__ == '__main__':
    unittest.main()
