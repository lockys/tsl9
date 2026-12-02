import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('tx_call', Path(__file__).resolve().parents[1] / 'scripts/verify-tx-call-boundary.py')
tx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tx)


class CompressedShiftTests(unittest.TestCase):
    def test_fields_and_pinned_encodings(self):
        # C.SLLI a2,2; C.SRLI a0,16; varied registers and shift amounts.
        for word, rd, initial, expected in (
            (0x060a, 12, 0xc0000001, 4),
            (0x8141, 10, 0x80010000, 0x8001),
            (0x0002 | (31 << 7) | (31 << 2), 31, 3, 0x80000000),
            (0x8001 | (7 << 7) | (1 << 2), 15, 0xffffffff, 0x7fffffff),
        ):
            regs = [0] * 32
            regs[rd] = initial
            tx.execute_c_shift(word.to_bytes(2, 'little'), regs)
            self.assertEqual(regs[rd], expected)

    def test_reject_reserved_hints_and_other_forms_without_mutation(self):
        for raw in (b'', b'\x02', b'\x02\x06\x00',
                    bytes.fromhex('0610'),  # RV32 shamt[5]
                    bytes.fromhex('0200'),  # rd=x0
                    bytes.fromhex('0206'),  # zero shift
                    bytes.fromhex('0180'),  # zero shift
                    bytes.fromhex('4191'),  # RV32 shamt[5]
                    bytes.fromhex('4185')):  # C.SRAI
            regs = [7] * 32
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                tx.execute_c_shift(raw, regs)
            self.assertEqual(regs, [7] * 32)


if __name__ == '__main__':
    unittest.main()
