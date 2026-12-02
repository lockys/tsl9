import unittest
from unittest.mock import patch
import aggregate_split_probe as probe

class AggregateSplit(unittest.TestCase):
    def test_fresh_aggregate_and_negative_controls(self):
        result=probe.experiment()
        self.assertFalse(result['passed'])
        self.assertTrue(result['isolated_checks_passed'])
        for mode,count in (('c',6324),('cpp',6325)):
            row=result['cases'][mode]
            self.assertEqual((row['inputs_original'],row['inputs_candidate']),(140,141))
            self.assertEqual(row['other_allocated_section_count'],count)
            self.assertEqual(row['global_weak_count'],6326)
            self.assertEqual(row['aliases_verified'],72)
            self.assertEqual(row['target_unplaced_bytes'],'17050000035505008280')
            self.assertEqual(row['candidate_target_relocations'],
                             [(0,23,0,'tsl9_b3da_data'),(4,24,0,'.Lpcrel_hi0')])
            for key in ('baseline_rebuilt_exact','other_allocated_sections_equal',
                        'other_relocation_rows_equal','global_weak_projection_equal',
                        'baseline_alias_rebuilt_exact','missing_definition_detected',
                        'duplicate_leaf_rejected','wrong_alias_rejected'):
                self.assertTrue(row[key],(mode,key))

    def test_wrong_helper_pin_rejected(self):
        with patch.object(probe,'AB_SHA','0'*64):
            with self.assertRaisesRegex(ValueError,'projection helper pin'): probe.experiment()

if __name__=='__main__': unittest.main()
