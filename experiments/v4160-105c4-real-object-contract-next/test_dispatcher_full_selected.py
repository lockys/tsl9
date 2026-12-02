#!/usr/bin/env python3
import unittest
import dispatcher_full_selected as probe


class FullSelectedGraphTest(unittest.TestCase):
    def test_direct_fragments_in_paired_selected_graph(self):
        result = probe.experiment()
        self.assertTrue(result['isolated_checks_passed'])
        self.assertFalse(result['passed'])
        for mode in ('c', 'cpp'):
            with self.subTest(mode=mode):
                row = result['profiles'][mode]['placed_observation']
                self.assertEqual((row['sections'], row['selected_bytes'], row['bin_different_bytes']),
                                 (6364, 76800, 0))
                self.assertEqual(row['direct_dispatcher_fragments'], 85)
                self.assertEqual(row['section_backed_aliases'], 73)
                self.assertEqual(row['existing_aggregate_definitions_preserved'], 8)
                self.assertTrue(row['combined_undefined_inventory_checked'])
                self.assertTrue(row['global_definition_collisions_checked'])
                self.assertEqual(row['assumed_addresses'], {'tsl9_boot_resident_40000': 0x40000})
                self.assertTrue(row['paired_sections_equal'])
                self.assertTrue(row['zero_pt_load'])
                self.assertEqual(row['missing_fragment_detected'], {'baseline': True, 'candidate': True})
                self.assertEqual(row['mutated_fragment_detected'], {'baseline': True, 'candidate': True})
                for label in ('baseline', 'candidate'):
                    self.assertEqual(row['wrong_alias_changed_fragments'][label]['internal'],
                                     ['.tsl9_ota_dispatch27'])
                    self.assertEqual(row['wrong_alias_changed_fragments'][label]['external'],
                                     ['.tsl9_ota_dispatch'])


if __name__ == '__main__':
    unittest.main()
