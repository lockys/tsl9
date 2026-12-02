import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('audit', Path(__file__).with_name('check.py'))
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class RangeTests(unittest.TestCase):
    def setUp(self):
        self.original = bytes(audit.SIZE)
        self.candidate = bytearray(self.original)
        self.candidate[10] = 1
        self.full = ['0x8000:0x1ac00']

    def test_conditional_positive(self):
        result = audit.audit(self.original, self.candidate, ['0x800a:0x800b'], self.full)
        self.assertTrue(result['conditional_range_check_passed'])
        self.assertFalse(result['firmware_ready'])
        self.assertFalse(result['physical_preservation_proved'])

    def test_change_outside(self):
        result = audit.audit(self.original, self.candidate, ['0x800b:0x800c'], self.full)
        self.assertEqual(result['outside_allowed_ranges'], [['0x800a', '0x800b']])
        self.assertFalse(result['conditional_range_check_passed'])

    def test_gap_at_end(self):
        result = audit.audit(self.original, self.original, [], ['0x8000:0x1abff'])
        self.assertEqual(result['coverage_gap_ranges'], [['0x1abff', '0x1ac00']])
        self.assertFalse(result['conditional_range_check_passed'])

    def test_bad_ranges_and_lengths(self):
        for ranges in (['0x7fff:0x8000'], ['0x8000:0x8000'],
                       ['0x8000:0x8002', '0x8001:0x8003']):
            with self.subTest(ranges=ranges), self.assertRaises(ValueError):
                audit.audit(self.original, self.original, ranges, self.full)
        with self.assertRaises(ValueError):
            audit.audit(self.original, b'', [], self.full)


if __name__ == '__main__':
    unittest.main()
