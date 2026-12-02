import unittest
from unittest.mock import patch
import dual_owner_probe as p

class DualOwner(unittest.TestCase):
    def test_actual_objects_and_negative_link_controls(self):
        result=p.experiment()
        self.assertFalse(result['passed'])
        self.assertTrue(result['isolated_checks_passed'])
        for mode in ('c','cpp'):
            case=result['cases'][mode]
            self.assertEqual(case['other_section_count'],47)
            self.assertEqual(case['combined_input_count'],3)
            self.assertTrue(case['non_target_section_projection_equal'])
            self.assertTrue(case['leaf_relocations_checked'])
            self.assertTrue(case['missing_and_duplicate_leaf_controls_passed'])
            self.assertTrue(case['unsplit_owner_controls_passed'])
            self.assertTrue(case['wrong_witness_controls_passed'])
            self.assertTrue(case['original_bin_targets_checked'])
            self.assertEqual(case['placed_leaf_bytes'],[x.hex() for x in p.TARGET_BYTES])

    def test_split_anchor_missing_or_duplicated_is_rejected(self):
        source=p.owner.OWNER.read_bytes()
        split=p.split_source(source)
        self.assertNotIn(p.AB_BLOCK,split)
        self.assertNotIn(p.owner.BLOCK,split)
        for block in (p.AB_BLOCK,p.owner.BLOCK):
            for invalid in (source.replace(block,b'',1),source+block):
                with self.assertRaisesRegex(ValueError,'owner block multiplicity'):
                    p.split_source(invalid)

    def test_wrong_input_pin_rejected_before_compilation(self):
        with patch.object(p,'AB_SHA','0'*64):
            with self.assertRaisesRegex(ValueError,'input pin'): p.experiment()

if __name__=='__main__': unittest.main()
