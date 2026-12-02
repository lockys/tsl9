import unittest
from unittest.mock import patch
import fresh_graph_probe as probe

class FreshGraph(unittest.TestCase):
    def test_fresh_stock_build_and_b3da_graph(self):
        report=probe.experiment()
        self.assertEqual(report['candidate'],'B3DA')
        self.assertTrue(report['isolated_checks_passed'])
        self.assertFalse(report['passed'])
        self.assertFalse(report['stock_gate']['flashable'])
        for mode in ('c','cpp'):
            self.assertEqual(report['profiles'][mode],{'sections':6364,'bytes':76800,
                                                      'bin_different_bytes':0,'zero_pt_load':True})

    def test_bad_helper_hash_fails_closed(self):
        with patch.object(probe,'HELPER_SHA','0'*64):
            with self.assertRaisesRegex(ValueError,'fresh helper identity'): probe.experiment()

if __name__=='__main__': unittest.main()
