"""Compare listing-path interpreter with arithmetic, including exceptional zero."""
import random
import unittest
import helper_reference as ref
import scaling_model as model


class HelperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = ref.load()

    def test_fixed_denominator(self):
        rng = random.Random(131)
        cases = [0, 1, 799, 800, 1599, 1600, 1601, (1600 << 32)-1,
                 1600 << 32, (1600 << 32)+1, (1 << 64)-1]
        cases += [rng.getrandbits(64) for _ in range(10000)]
        for n in cases:
            lo, hi = ref.run(n, 1600, self.program)
            self.assertEqual((hi << 32) | lo, n // 1600, hex(n))
        for d in (0, 1, 65536, 65537, 104000, 0xffffffff):
            for scale in (0, 1, 1599, 1600, 65535):
                lo, _ = ref.run(d * scale + 800, 1600, self.program)
                self.assertEqual(model.scaled_quotient(d, scale), lo)

    def test_zero_divisor_is_not_skipped(self):
        # This is candidate control flow using RISC-V DIVU-by-zero semantics,
        # not Python division and not a claim about a physical exception policy.
        for n, expected in ((0, (1, 1)), (1, (1, 1)),
                            (0xffffffff, (2, 1)), (1 << 32, (2, 1)),
                            (1 << 40, (257, 1)), ((1 << 64)-1, (1, 1))):
            self.assertEqual(ref.run(n, 0, self.program), expected)
        with self.assertRaises(ZeroDivisionError):
            _ = 1 // 0

    def test_inputs_and_other_denominators(self):
        for n, d in [(-1, 1), (1 << 64, 1), (1, -1), (1, 1 << 64)]:
            with self.assertRaises(ValueError): ref.run(n, d, self.program)
        for d in (1, 2, 65535, 65536, 0xffffffff, 1 << 32, (1 << 64)-1):
            for n in (0, 1, d-1, d, min(d+1, (1 << 64)-1), (1 << 64)-1):
                lo, hi = ref.run(n, d, self.program)
                self.assertEqual((hi << 32) | lo, n // d)


if __name__ == '__main__':
    unittest.main(verbosity=2)
