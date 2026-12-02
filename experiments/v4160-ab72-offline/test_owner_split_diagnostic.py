#!/usr/bin/env python3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import owner_split_diagnostic as probe

class OwnerSplitDiagnostic(unittest.TestCase):
    def test_fresh_owner_split_and_placed_leaf(self):
        report=probe.main()
        self.assertTrue(report['isolated_checks_passed'])
        self.assertFalse(report['passed'])
        for mode in ('c','cpp'):
            with self.subTest(mode=mode):
                row=report['cases'][mode]
                self.assertTrue(row['original_matches_saved_section_projection'])
                self.assertTrue(row['other_section_projection_equal'])
                self.assertEqual(row['other_section_count'],48)
                self.assertEqual(row['candidate_placed_bytes'],'17150020034555378280')
                self.assertEqual(row['original_target_unplaced_bytes'],row['candidate_placed_bytes'])
                self.assertTrue(row['extra_leaf_fpic'])
                self.assertFalse(row['manifest_only_matches_original'])
                self.assertEqual(row['manifest_only_placed_bytes'],'37c50020034575ee8280')

    def test_changed_expected_owner_hash_rejected(self):
        with patch.dict(probe.PINS,{probe.OWNER:'0'*64}):
            with self.assertRaisesRegex(ValueError,'input pin'):
                probe.main()

    def test_missing_saved_owner_fails_closed(self):
        with tempfile.TemporaryDirectory() as td, patch.object(probe,'BASELINE',Path(td)):
            with self.assertRaisesRegex(ValueError,'saved owner missing'):
                probe.main()

if __name__=='__main__': unittest.main()
