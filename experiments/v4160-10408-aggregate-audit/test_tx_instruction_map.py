#!/usr/bin/env python3
"""Offline validation and negative controls for recorded TX differences."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('tx_map', Path(__file__).with_name('tx_instruction_map.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
RECEIPT = Path(__file__).with_name('tx_difference_fixture.json')


class MapTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = m.BIN.read_bytes()
        cls.receipt = json.loads(RECEIPT.read_text(encoding='utf-8'))

    def test_reconstruct(self):
        orig, cand, changed = m.construct(self.image, self.receipt)
        self.assertEqual(len(orig), 280)
        self.assertEqual(len(changed), 93)
        self.assertEqual(m.digest(cand), m.CANDIDATE_SHA)

    def test_corrupt_or_duplicate_rejected(self):
        for mutation in ('duplicate', 'original', 'candidate', 'different_cpp'):
            value = copy.deepcopy(self.receipt)
            rows = value['modes']['c']['original_bin_comparison']['sections'][0]['bytes']
            if mutation == 'duplicate':
                rows[1] = rows[0].copy()
            elif mutation == 'original':
                rows[0]['original'] ^= 1
            elif mutation == 'candidate':
                rows[0]['candidate'] ^= 1
            else:
                rows[0]['candidate'] ^= 1
            if mutation != 'different_cpp':
                value['modes']['cpp']['original_bin_comparison']['sections'][0]['bytes'] = copy.deepcopy(rows)
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                m.construct(self.image, value)


if __name__ == '__main__':
    unittest.main()
