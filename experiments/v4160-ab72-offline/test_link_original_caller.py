#!/usr/bin/env python3
import unittest
import link_original_caller as probe

class CallerLink(unittest.TestCase):
    def test_saved_real_caller_and_candidate(self):
        result=probe.experiment()
        self.assertTrue(result['isolated_checks_passed'])
        self.assertFalse(result['passed'])
        for mode in ('c','cpp'):
            with self.subTest(mode=mode):
                row=result['cases'][mode]
                self.assertEqual(row['caller_jal'],'ef702f88')
                self.assertEqual(row['leaf_bytes'],'17150020034555378280')
                for k in ('strict_undefined','missing_candidate_rejected','duplicate_candidate_rejected',
                          'missing_data_rejected','wrong_data_detected'):
                    self.assertTrue(row[k])

if __name__=='__main__':
    unittest.main()
