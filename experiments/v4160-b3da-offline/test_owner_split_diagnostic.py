import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import owner_split_diagnostic as probe

class OwnerSplit(unittest.TestCase):
    def test_fresh_split_and_original_profile(self):
        result=probe.experiment()
        self.assertTrue(result['isolated_checks_passed'])
        self.assertFalse(result['passed'])
        for mode in ('c','cpp'):
            row=result['cases'][mode]
            self.assertTrue(row['original_matches_saved_section_projection'])
            self.assertTrue(row['other_section_projection_equal'])
            self.assertEqual(row['other_section_count'],48)
            self.assertEqual(row['candidate_placed_bytes'],'171500200355c5b18280')
            self.assertEqual(row['original_target_unplaced_bytes'],row['candidate_placed_bytes'])
            self.assertTrue(row['extra_leaf_fpic'])
            self.assertFalse(row['manifest_only_matches_original'])
            self.assertEqual(row['manifest_only_placed_bytes'],'37c50020035565ef8280')

    def test_wrong_owner_hash_rejected(self):
        with patch.dict(probe.PINS,{probe.OWNER:'0'*64}):
            with self.assertRaisesRegex(ValueError,'input pin'): probe.experiment()

    def test_absent_saved_owner_rejected(self):
        with tempfile.TemporaryDirectory() as td,patch.object(probe,'BASELINE',Path(td)):
            with self.assertRaises(FileNotFoundError): probe.experiment()

if __name__=='__main__': unittest.main()
