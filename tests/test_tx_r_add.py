import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('tx_call', Path(__file__).resolve().parents[1] / 'scripts/verify-tx-call-boundary.py')
tx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tx)


def add(rd, rs1, rs2):
    return ((rs2 << 20) | (rs1 << 15) | (rd << 7) | 0x33).to_bytes(4, 'little')


class RAddTests(unittest.TestCase):
    def test_operands_wrap_and_alias(self):
        r = [0] * 32
        r[4], r[29] = 0xffffffff, 3
        tx.execute_r_add(add(4, 4, 29), r)
        self.assertEqual(r[4], 2)
        tx.execute_r_add(add(31, 29, 4), r)
        self.assertEqual(r[31], 5)

    def test_zero_register(self):
        r = [123] + [7] * 31
        tx.execute_r_add(add(5, 0, 1), r)
        self.assertEqual((r[0], r[5]), (0, 7))
        tx.execute_r_add(add(0, 1, 1), r)
        self.assertEqual(r[0], 0)

    def test_reject_other_forms(self):
        valid = int.from_bytes(add(5, 6, 7), 'little')
        for raw in (b'', add(5, 6, 7)[:3], (valid ^ 1).to_bytes(4, 'little'),
                    (valid | (1 << 12)).to_bytes(4, 'little'),
                    (valid | (1 << 25)).to_bytes(4, 'little'),
                    (valid | (1 << 30)).to_bytes(4, 'little')):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                tx.execute_r_add(raw, [0] * 32)


if __name__ == '__main__':
    unittest.main()
