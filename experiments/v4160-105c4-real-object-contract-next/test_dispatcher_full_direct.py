#!/usr/bin/env python3
import unittest
import dispatcher_full_direct as probe


class DispatcherFullDirectTest(unittest.TestCase):
    def test_all_fragments_both_profiles_and_controls(self):
        result = probe.experiment()
        self.assertTrue(result['isolated_checks_passed'])
        self.assertFalse(result['passed'])
        for mode in ('c', 'cpp'):
            with self.subTest(mode=mode):
                row = result['profiles'][mode]
                self.assertEqual((row['fragments'], row['bytes']), (85, 3124))
                self.assertEqual((row['internal_section_backed_symbols'], row['external_numerical_witnesses']), (8, 61))
                for field in ('independent_and_reference_equal', 'strict_external_control',
                              'missing_fragment_control', 'wrong_internal_alias_control', 'zero_pt_load'):
                    self.assertTrue(row[field], field)


if __name__ == '__main__':
    unittest.main()
