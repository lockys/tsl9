import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('boundary', ROOT / 'scripts/verify-tx-call-boundary.py')
boundary = importlib.util.module_from_spec(spec)
spec.loader.exec_module(boundary)


class CompressedLiTests(unittest.TestCase):
    def test_fixed_encodings(self):
        # c.li a2,0; c.li a0,31; c.li a0,-32; c.li a0,-1
        for raw, rd, value in [('0146', 12, 0), ('8547', 15, 1),
                               ('0546', 12, 1), ('8145', 11, 0), ('8545', 11, 1),
                               ('7d45', 10, 31),
                               ('0155', 10, 0xffffffe0), ('7d55', 10, 0xffffffff)]:
            with self.subTest(raw=raw):
                regs = list(range(32))
                boundary.execute_c_li(bytes.fromhex(raw), regs)
                expected = list(range(32)); expected[rd] = value
                self.assertEqual(regs, expected)

    def test_reject_other_encodings_and_hint(self):
        for raw in ('0140', '0186', '0046', '01', '014600'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                boundary.execute_c_li(bytes.fromhex(raw), [0] * 32)


if __name__ == '__main__':
    unittest.main()
