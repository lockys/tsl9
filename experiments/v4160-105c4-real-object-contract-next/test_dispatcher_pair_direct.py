#!/usr/bin/env python3
import unittest
import dispatcher_pair_direct as probe


class DispatcherPairDirectTest(unittest.TestCase):
    def test_real_pair_and_negative_controls(self):
        result = probe.experiment()
        self.assertTrue(result['isolated_checks_passed'])
        self.assertFalse(result['passed'])
        for mode in ('c', 'cpp'):
            with self.subTest(mode=mode):
                row = result['cases'][mode]
                self.assertEqual((row['direct_fragment_objects'], row['bytes']), (2, 178))
                self.assertEqual(set(row['missing_providers_detected']), set(probe.WITNESSES))
                for field in ('reference_equal', 'independent_links_equal', 'missing_fragment_detected',
                              'wrong_provider_detected', 'changed_object_byte_detected', 'zero_pt_load'):
                    self.assertTrue(row[field], field)


if __name__ == '__main__':
    unittest.main()
