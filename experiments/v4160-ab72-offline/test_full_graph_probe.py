#!/usr/bin/env python3
import unittest
import full_graph_probe as probe

class FullGraph(unittest.TestCase):
    def test_both_profiles_with_direct_fragments(self):
        result=probe.experiment()
        self.assertFalse(result['passed'])
        self.assertTrue(result['isolated_checks_passed'])
        for mode in ('c','cpp'):
            with self.subTest(mode=mode):
                graph=result['profiles'][mode]['placed_observation']
                self.assertTrue(graph['paired_sections_equal'])
                self.assertEqual(graph['direct_fragments'],85)
                self.assertEqual(graph['section_backed_aliases'],73)
                for kind in ('baseline','candidate'):
                    row=graph['cases'][kind]
                    self.assertEqual((row['sections'],row['bytes'],row['bin_different_bytes']),(6364,76800,0))
                    self.assertTrue(row['zero_pt_load'])
                    self.assertEqual(row['target_bytes'],'17150020034555378280')
                    self.assertEqual(row['caller_jal'],'0x13af0 -> 0xab72')
                self.assertEqual(graph['cases']['candidate']['undefined_without_witnesses'],
                                 ['tsl9_ab72_data','tsl9_boot_resident_40000'])
                self.assertTrue(graph['cases']['candidate']['wrong_data_and_mutated_target_detected'])

if __name__=='__main__': unittest.main()
