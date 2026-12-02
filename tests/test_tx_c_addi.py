import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('tx', Path(__file__).resolve().parents[1] / 'scripts/verify-tx-call-boundary.py')
tx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tx)


class CompressedAddImmediateTests(unittest.TestCase):
    def test_hand_encoded_values_and_wrap(self):
        # C.ADDI a5,6 / a5,-2 / sp,-32; C.ADDI16SP sp,+32 / -512 / +496.
        for raw, rd, initial, expected in (
            ('9907', 15, 0xfffffffd, 3), ('f917', 15, 1, 0xffffffff),
            ('0111', 2, 0x10, 0xfffffff0), ('0561', 2, 0xfffffff0, 0x10),
            ('0171', 2, 0, 0xfffffe00), ('7d61', 2, 0xffffff00, 0xf0),
        ):
            with self.subTest(raw=raw):
                regs = [0] * 32
                regs[rd] = initial
                tx.execute_c_addi(bytes.fromhex(raw), regs)
                self.assertEqual(regs[rd], expected)

    def test_reject_hints_reserved_and_other_forms_without_mutation(self):
        for raw in ('0100', '0500', '8100', '0161', '8161', '0146', '00', '990700'):
            regs = [7] * 32
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                tx.execute_c_addi(bytes.fromhex(raw), regs)
            self.assertEqual(regs, [7] * 32)


if __name__ == '__main__':
    unittest.main()
