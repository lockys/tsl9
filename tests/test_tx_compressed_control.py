import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('tx', Path(__file__).resolve().parents[1] / 'scripts/verify-tx-call-boundary.py')
tx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tx)


class CompressedControlTests(unittest.TestCase):
    def test_jump_offsets(self):
        # Independently hand encoded C.J: +2, -2, +2046, -2048.
        for raw, pc, target in [('09a0', 100, 102), ('fdbf', 100, 98),
                                ('fdaf', 0xfffffffe, 2044), ('01b0', 2, 0xfffff802),
                                ('45b7', 0x8b6a, 0x8b0a), ('f9bf', 0x8b2c, 0x8b0a)]:
            with self.subTest(raw=raw):
                self.assertEqual(tx.compressed_target(bytes.fromhex(raw), [0] * 32, pc), target)

    def test_branches(self):
        # C.BEQZ x8,+2; C.BNEZ x15,-2; C.BEQZ x8,-256; C.BNEZ x15,+254.
        regs = [0] * 32
        for raw, pc, expected in [('09c0', 100, 102), ('fdff', 100, 102),
                                  ('01d0', 2, 0xffffff02), ('fdef', 0xfffffffe, 0)]:
            self.assertEqual(tx.compressed_target(bytes.fromhex(raw), regs, pc), expected)
        regs[15] = 1
        self.assertEqual(tx.compressed_target(bytes.fromhex('fdff'), regs, 100), 98)
        self.assertEqual(tx.compressed_target(bytes.fromhex('fdef'), regs, 0xfffffffe), 252)

    def test_indirect_and_invalid(self):
        regs = [0] * 32
        regs[15], regs[6] = 0x1235, 0xffffffff
        self.assertEqual(tx.compressed_target(bytes.fromhex('8297'), regs, 0), 0x1234)
        self.assertEqual(tx.compressed_target(bytes.fromhex('0283'), regs, 0), 0xfffffffe)
        for raw in ('', '82', '828000', '0280', '0290', '8697', '0146', '00a0'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                tx.compressed_target(bytes.fromhex(raw), regs, 0)


if __name__ == '__main__':
    unittest.main()
