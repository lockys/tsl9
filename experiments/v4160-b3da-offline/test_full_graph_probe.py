import unittest
import full_graph_probe as probe

class FullGraph(unittest.TestCase):
    def test_full_selected_graph(self):
        result=probe.experiment()
        self.assertFalse(result['passed'])
        self.assertTrue(result['isolated_checks_passed'])
        for mode in ('c','cpp'):
            row=result['profiles'][mode]['placed_observation']
            self.assertTrue(row['paired_sections_equal'])
            self.assertEqual(row['direct_fragments'],85)
            for kind in ('baseline','candidate'):
                case=row['cases'][kind]
                self.assertEqual((case['sections'],case['bytes'],case['bin_different_bytes']),
                                 (6364,76800,0))
                self.assertTrue(case['zero_pt_load'])
                self.assertEqual(case['target_bytes'],'171500200355c5b18280')
                self.assertEqual(case['caller_jal'],'0x13a2e -> 0xb3da')
                self.assertEqual(case['placed_candidate_aliases_verified'],72)
            for key in ('wrong_data_and_mutated_target_detected','placed_alias_mutation_detected',
                        'duplicate_placed_alias_detected','selected_nontarget_mutation_detected'):
                self.assertTrue(row['cases']['candidate'][key],(mode,key))

if __name__=='__main__': unittest.main()
