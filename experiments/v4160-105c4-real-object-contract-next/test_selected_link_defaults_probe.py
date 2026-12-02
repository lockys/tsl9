#!/usr/bin/env python3
import os
from pathlib import Path
import unittest

import aggregate_insert_probe as aggregate
import selected_link_defaults_probe as probe

BASELINE = Path(os.environ.get('TSL9_AGGREGATE_BASELINE',
    r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'))


class SelectedDefaultProviderTests(unittest.TestCase):
    def test_real_reference_derived_provider_both_profiles(self):
        result = aggregate.experiment(BASELINE, placed_observer=probe.observe)
        self.assertFalse(result['passed'])
        for mode in ('c', 'cpp'):
            with self.subTest(mode=mode):
                row = result['cases'][mode]['placed_observation']
                self.assertEqual((row['selected_sections'], row['selected_bytes']), (6279, 73676))
                self.assertEqual(row['reference_different_bytes'], 0)
                self.assertTrue(row['candidate_baseline_equal'])
                self.assertTrue(row['missing_default_provider_detected'])
                self.assertTrue(row['zero_pt_load'])
                self.assertEqual((row['symbol_address'], row['symbol_size']), ('0x1a69c', 4))
                self.assertNotIn(probe.DEFAULT, row['remaining_numeric_witnesses'])
                self.assertEqual(len(row['remaining_numeric_witnesses']), 5)

    def test_real_provider_byte_flip_is_detected(self):
        def changed(mode, baseline, candidate, work, ELF, linker, mapping):
            return probe.observe(mode, baseline, candidate, work, ELF, linker, mapping, flip_default=True)
        with self.assertRaisesRegex(ValueError, 'linked provider differs from reference'):
            aggregate.experiment(BASELINE, placed_observer=changed)


if __name__ == '__main__':
    unittest.main()
