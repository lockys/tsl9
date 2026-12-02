import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('tx_call', Path(__file__).resolve().parents[1] / 'scripts/verify-tx-call-boundary.py')
tx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tx)


def c_add(rd, rs2):
    return (0x9002 | (rd << 7) | (rs2 << 2)).to_bytes(2, 'little')


class CompressedAddTests(unittest.TestCase):
    def test_fields_wrap_and_alias(self):
        regs = [99] + [0] * 31
        regs[12], regs[15] = 0xffffffff, 3
        tx.execute_c_add(bytes.fromhex('3e96'), regs)  # c.add a2,a5
        self.assertEqual((regs[0], regs[12]), (0, 2))
        tx.execute_c_add(c_add(31, 31), regs)
        self.assertEqual(regs[31], 0)
        regs[31] = 0x80000001
        tx.execute_c_add(c_add(31, 31), regs)
        self.assertEqual(regs[31], 2)

    def test_reject_hints_control_and_other_encodings(self):
        valid = int.from_bytes(c_add(4, 5), 'little')
        for raw in (b'', b'\x02', c_add(4, 5) + b'\0', c_add(0, 5),
                    c_add(4, 0), c_add(0, 0),
                    (valid ^ 0x1000).to_bytes(2, 'little'),
                    (valid ^ 1).to_bytes(2, 'little'),
                    (valid ^ 0x2000).to_bytes(2, 'little')):
            regs = [7] * 32
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                tx.execute_c_add(raw, regs)
            self.assertEqual(regs, [7] * 32)


if __name__ == '__main__':
    unittest.main()
