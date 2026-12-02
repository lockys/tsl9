#!/usr/bin/env python3
import copy
import hashlib
import tempfile
import unittest
from pathlib import Path
import fresh_graph_probe as probe

class FreshGraph(unittest.TestCase):
    def test_fresh_build_and_candidate_graph(self):
        report=probe.experiment()
        self.assertFalse(report['passed'])
        self.assertTrue(report['isolated_checks_passed'])
        for mode in ('c','cpp'):
            self.assertEqual(report['profiles'][mode],{'sections':6364,'bytes':76800,
                                                      'bin_different_bytes':0,'zero_pt_load':True})

    def test_gate_result_rejects_wrong_inventory(self):
        report={'passed':True,'flashable':False,'uses_historical_object_for_comparison':False,
                'original_coordinate_layout_proved':False,'relocation_semantics_proved':False,
                'tx_candidate_integrated':False,'candidate_bytes_read':0,'excluded_read':False,
                'results':[{'mode':m,'fresh_objects':140,'candidate_aliases':72,'remaining_undefined':7}
                           for m in ('c','cpp')]}
        probe.validate_gate(report)
        for key,value in (('passed',False),('flashable',True),('excluded_read',True),
                          ('candidate_bytes_read',1),('results',[])):
            altered=copy.deepcopy(report); altered[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError): probe.validate_gate(altered)

    def test_hash_mutation_and_absence_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); path=root/'obj'; path.write_bytes(b'original')
            pins={'obj':hashlib.sha256(b'original').hexdigest()}
            probe.verify_files(root,pins)
            path.write_bytes(b'mutated')
            with self.assertRaisesRegex(ValueError,'file identity'): probe.verify_files(root,pins)
            path.unlink()
            with self.assertRaises(FileNotFoundError): probe.verify_files(root,pins)

if __name__=='__main__': unittest.main()
