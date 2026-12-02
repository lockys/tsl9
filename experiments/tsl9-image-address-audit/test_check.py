import unittest
from unittest.mock import patch
import check


class CoverageTests(unittest.TestCase):
    def test_real_sources(self):
        check.main()

    def test_synthetic_positive_is_only_coverage(self):
        self.assertTrue(check.covers(0x40000, 4, 0x40000, 4))
        self.assertTrue(check.covers(0x3ffff, 5, 0x40000, 4))

    def test_app_and_boundaries(self):
        self.assertFalse(check.covers(0x8000, 76800, 0x40000, 4))
        self.assertTrue(check.covers(0x8000, 76800, 0x1abff, 1))
        self.assertFalse(check.covers(0x8000, 76800, 0x1abff, 2))
        self.assertFalse(check.covers(0x40000, 3, 0x40000, 4))

    def test_invalid_or_wrapping(self):
        for args in [(0, 0, 0, 1), (0xffffffff, 2, 0, 1),
                     (0, 1, 0xffffffff, 2), (-1, 1, 0, 1), (0, 1, 0, 0)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                check.covers(*args)

    def test_identity_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            check.audit('apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin', 76800, '0' * 64, 0x8000)

    def test_missing_file_rejected(self):
        with self.assertRaises(FileNotFoundError):
            check.audit('nonexistent-image', 1, '0' * 64, 0)


if __name__ == '__main__':
    unittest.main()
