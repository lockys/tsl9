import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('tx_call', Path(__file__).resolve().parents[1] / 'scripts/verify-tx-call-boundary.py')
tx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tx)


class CompressedMoveTests(unittest.TestCase):
    def test_hand_encoded_fields_and_alias(self):
        regs = [99] + [0] * 31
        regs[10] = 0x12345678
        tx.execute_c_mv(bytes.fromhex('2a89'), regs)  # c.mv x18,x10 (TX)
        self.assertEqual((regs[0], regs[18]), (0, 0x12345678))
        regs[31] = 0x1ffffffff
        tx.execute_c_mv(bytes.fromhex('fe8f'), regs)  # c.mv x31,x31
        self.assertEqual(regs[31], 0xffffffff)
        regs[1] = 42
        tx.execute_c_mv(bytes.fromhex('8680'), regs)  # c.mv x1,x1
        self.assertEqual(regs[1], 42)

    def test_reject_hint_jr_reserved_and_other_encodings(self):
        for raw in (b'', b'\x02', bytes.fromhex('2a8900'),
                    bytes.fromhex('1680'),  # rd=x0, rs2=x5: hint
                    bytes.fromhex('0282'),  # rd=x4, rs2=x0: C.JR
                    bytes.fromhex('0280'),  # rd=rs2=x0: reserved
                    bytes.fromhex('2a99'),  # C.ADD
                    bytes.fromhex('2b89'),  # wrong quadrant
                    bytes.fromhex('2aa9')):  # wrong funct3
            regs = [7] * 32
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                tx.execute_c_mv(raw, regs)
            self.assertEqual(regs, [7] * 32)


if __name__ == '__main__':
    unittest.main()
