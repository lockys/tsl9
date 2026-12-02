"""Regression checks against the pinned offline images, without writing output."""
import importlib.util
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('initializer_audit', HERE / 'initializer-audit.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
FOLDER = audit.ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs'


class InitializerAuditTests(unittest.TestCase):
    def test_versions_and_observed_words(self):
        for pin, name, reset, source, size, expected in (
            ('current', 'ID-2966-V4.1.60-decoded.bin', 0x186aa, 0x1ab60, 128,
             {0x2c: 0x20004088, 0x3c: 0x20004080, 0x54: 0x2000c29c}),
            ('legacy', 'ID-2581-V4.1.00-decoded.bin', 0x183fe, 0x1a7e0, 136,
             {0x2c: 0x20004090, 0x3c: 0x20004088, 0x54: 0x2000c298}),
        ):
            with self.subTest(pin=pin):
                result = audit.analyze((FOLDER / name).read_bytes(), pin, reset)
                self.assertEqual(result['startup']['initializer_source'], source)
                self.assertEqual(result['startup']['initialized_bytes'], size)
                words = {row['destination'] - result['startup']['initial_gp']: row['value']
                         for row in result['address_shaped_words']}
                for offset, value in expected.items():
                    self.assertEqual(words[offset], value)
                self.assertEqual(words[4], 0x4000c)
                self.assertEqual(words[0x14], 0x40012)
                self.assertEqual(words[0x34], 0x40018)

    def test_modified_image_is_rejected(self):
        image = bytearray((FOLDER / 'ID-2966-V4.1.60-decoded.bin').read_bytes())
        image[0x1ab60 - 0x8000] ^= 1
        with self.assertRaisesRegex(ValueError, 'digest mismatch'):
            audit.analyze(image, 'current', 0x186aa)


if __name__ == '__main__':
    unittest.main()
