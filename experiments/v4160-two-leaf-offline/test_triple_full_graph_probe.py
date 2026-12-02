#!/usr/bin/env python3
import unittest
import triple_full_graph_probe as p

class TripleGraph(unittest.TestCase):
    def test_direct_full_graph(self):
        result=p.experiment()
        self.assertFalse(result['passed'])
        self.assertTrue(result['isolated_checks_passed'])
        for mode in ('c','cpp'):
            profile=result['profiles'][mode]
            self.assertEqual(profile['fragments'],85)
            graph=profile['placed_observation']
            self.assertTrue(graph['paired_sections_equal'])
            self.assertEqual(graph['direct_fragments'],85)
            self.assertEqual(graph['assumed_addresses'],{'tsl9_boot_resident_40000':0x40000})
            for label in ('baseline','candidate'):
                row=graph['cases'][label]
                self.assertEqual((row['sections'],row['bytes'],row['bin_different_bytes']),(6364,76800,0))
                self.assertTrue(row['zero_pt_load'])
                self.assertEqual(row['target_bytes'],['17150020034555378280','171500200355c5b18280','034535007115133515008280'])
                self.assertEqual(row['third_callers'],['0x1094c -> 0x105c4','0x10be4 -> 0x105c4'])
                self.assertEqual(row['caller_jals'],['0x13af0 -> 0xab72','0x13a2e -> 0xb3da'])
                self.assertEqual(row['placed_candidate_aliases_verified'],72)
            candidate=graph['cases']['candidate']
            self.assertEqual(candidate['undefined_without_witnesses'],
                             ['tsl9_ab72_data','tsl9_b3da_data','tsl9_boot_resident_40000'])
            for control in ('wrong_data_and_mutated_target_detected','placed_alias_mutation_detected',
                            'duplicate_placed_alias_detected','selected_nontarget_mutation_detected','third_target_mutation_detected',
                            'wrong_predicate_graph_detected'):
                self.assertTrue(candidate[control],control)
            self.assertGreater(candidate['wrong_predicate_different_bytes'],0)

if __name__=='__main__': unittest.main()
