#!/usr/bin/env python3
"""Negative controls for compact diagnostic's original-byte comparison."""
import importlib.util
from pathlib import Path
import unittest

path = Path(__file__).with_name('diagnostic_compact_fresh.py')
spec = importlib.util.spec_from_file_location('diag', path)
diag = importlib.util.module_from_spec(spec)
spec.loader.exec_module(diag)


class CompareTest(unittest.TestCase):
    def test_diff_offsets_and_counts(self):
        ref = bytes(range(16))
        snap = {'first': ('output', 0x8002, 3, bytes([2, 9, 4])),
                'second': ('output2', 0x8008, 3, bytes([8, 9, 11]))}
        result = diag.compare_original(snap, ref)
        self.assertEqual((result['different_bytes'], result['different_sections']), (2, 2))
        self.assertEqual([d['first_address'] for d in result['sections']], [0x8003, 0x800a])
        self.assertEqual(result['sections'][0]['bytes'], [{'address': 0x8003, 'candidate': 9, 'original': 3}])
        self.assertEqual(result['sections'][1]['bytes'], [{'address': 0x800a, 'candidate': 11, 'original': 10}])
        self.assertEqual(diag.compare_original({'x': ('x', 0x8000, 2, ref[:2])}, ref)['different_bytes'], 0)

    def test_out_of_range_and_incorrect_lengths_fail(self):
        for start, size, data in ((0x7fff, 1, b'\0'), (0x800f, 2, b'\0\0'), (0x8000, 2, b'\0')):
            with self.subTest(start=start, size=size), self.assertRaisesRegex(ValueError, 'original BIN range'):
                diag.compare_original({'x': ('x', start, size, data)}, bytes(16))


if __name__ == '__main__':
    unittest.main()
