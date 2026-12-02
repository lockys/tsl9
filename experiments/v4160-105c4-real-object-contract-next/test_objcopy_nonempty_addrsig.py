#!/usr/bin/env python3
import os
from pathlib import Path
import tempfile
import unittest

import objcopy_nonempty_addrsig as probe

BASELINE = Path(os.environ.get('TSL9_AGGREGATE_BASELINE',
    r'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'))


class NonemptyObjcopyTests(unittest.TestCase):
    def test_real_owner(self):
        result = probe.experiment(BASELINE)
        self.assertFalse(result['passed'])
        self.assertFalse(result['flashable'])
        for mode in ('c', 'cpp'):
            with self.subTest(mode=mode):
                case = result['cases'][mode]
                self.assertEqual((case['input_target']['index'], case['input_target']['encoding']), (145, '9101'))
                variants = case['variants']
                for name in ('plain', 'unmatched'):
                    self.assertEqual(variants[name]['link_status'], 'linked')
                    self.assertTrue(variants[name]['raw_equal'])
                    self.assertEqual(variants[name]['symbol_names_changed_at_old_indices'], 0)
                target = variants['target']
                self.assertEqual(target['link_status'], 'unlinked')
                self.assertTrue(target['raw_equal'])
                self.assertEqual(target['symbol_names_changed_at_old_indices'], 14)
                self.assertEqual(target['numeric_name_at_old_target_index'], 'tsl9_feature_state_records_block_105b4')
                self.assertFalse(target['numeric_lookup_is_identity'])

    def test_rejects_missing_baseline(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ValueError, 'missing baseline owner'):
                probe.experiment(Path(temp))


if __name__ == '__main__':
    unittest.main()
