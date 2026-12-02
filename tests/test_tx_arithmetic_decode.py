import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('boundary', Path(__file__).resolve().parents[1] / 'scripts/verify-tx-call-boundary.py')
tx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tx)


class ArithmeticDecodeTests(unittest.TestCase):
    def test_addi_signed_bounds_and_wrap(self):
        # addi x5,x6,2047 / -2048 / -1
        for raw, initial, expected in (('9302f37f', 1, 2048),
                                       ('93020380', 0, 0xfffff800),
                                       ('9302f3ff', 0, 0xffffffff)):
            with self.subTest(raw=raw):
                regs = [0] * 32
                regs[6] = initial
                tx.execute_mul_addi(bytes.fromhex(raw), regs)
                self.assertEqual(regs[5], expected)

    def test_mul_and_zero_register(self):
        regs = [123] + [0] * 31
        regs[6], regs[7] = 0xffffffff, 3
        tx.execute_mul_addi(bytes.fromhex('b3027302'), regs)  # mul x5,x6,x7
        self.assertEqual((regs[0], regs[5]), (0, 0xfffffffd))
        regs[0] = 123
        tx.execute_mul_addi(bytes.fromhex('9302f0ff'), regs)  # addi x5,x0,-1
        self.assertEqual((regs[0], regs[5]), (0, 0xffffffff))
        tx.execute_mul_addi(bytes.fromhex('13000300'), regs)  # addi x0,x6,0
        self.assertEqual(regs[0], 0)
        regs[0] = 123
        tx.execute_mul_addi(bytes.fromhex('b3020302'), regs)  # mul x5,x6,x0
        self.assertEqual((regs[0], regs[5]), (0, 0))

    def test_reject_invalid_without_mutation(self):
        for raw in ('', '9302f3', '9302f37f00', '9302f37e00',
                    '9312f37f', 'b3127302', 'b3027300', 'b3027306'):
            regs = list(range(32))
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                tx.execute_mul_addi(bytes.fromhex(raw), regs)
            self.assertEqual(regs, list(range(32)))


if __name__ == '__main__':
    unittest.main()
