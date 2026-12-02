#!/usr/bin/env python3
import contextlib
import copy
import io
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import fresh_triple_graph_probe as p


def stock_report():
    return {'passed':True,'flashable':False,'uses_historical_object_for_comparison':False,
            'original_coordinate_layout_proved':False,'relocation_semantics_proved':False,
            'tx_candidate_integrated':False,'candidate_bytes_read':0,'excluded_read':False,
            'results':[{'mode':m,'fresh_objects':140,'candidate_aliases':72,'remaining_undefined':7}
                       for m in ('c','cpp')]}


class FreshTripleGraph(unittest.TestCase):
    def test_fresh_build_and_graph(self):
        report=p.experiment()
        self.assertFalse(report['passed']); self.assertTrue(report['isolated_checks_passed'])
        for mode in ('c','cpp'):
            row=report['profiles'][mode]
            self.assertEqual((row['sections'],row['bytes'],row['bin_different_bytes']),(6364,76800,0))
            self.assertTrue(row['zero_pt_load'])
            self.assertEqual(row['targets'],['17150020034555378280','171500200355c5b18280','034535007115133515008280'])
            self.assertEqual(len(row['callers']),2)
            self.assertEqual(row['third_callers'],['0x1094c -> 0x105c4','0x10be4 -> 0x105c4'])
            self.assertGreater(row['wrong_predicate_different_bytes'],0)

    def test_graph_validator_rejects_changed_third_evidence(self):
        base={'sections':6364,'bytes':76800,'bin_different_bytes':0,'zero_pt_load':True,
              'target_bytes':['17150020034555378280','171500200355c5b18280','034535007115133515008280'],
              'caller_jals':['0x13af0 -> 0xab72','0x13a2e -> 0xb3da'],
              'third_callers':['0x1094c -> 0x105c4','0x10be4 -> 0x105c4'],
              'placed_candidate_aliases_verified':72,
              'undefined_without_witnesses':['tsl9_ab72_data','tsl9_b3da_data','tsl9_boot_resident_40000'],
              'wrong_data_and_mutated_target_detected':True,'placed_alias_mutation_detected':True,
              'duplicate_placed_alias_detected':True,'selected_nontarget_mutation_detected':True,
              'third_target_mutation_detected':True,'wrong_predicate_graph_detected':True,
              'wrong_predicate_different_bytes':1}
        graph={'paired_sections_equal':True,'direct_fragments':85,
               'cases':{'baseline':copy.deepcopy(base),'candidate':copy.deepcopy(base)}}
        report={'isolated_checks_passed':True,'passed':False,
                'profiles':{m:{'placed_observation':copy.deepcopy(graph)} for m in ('c','cpp')}}
        p.validate_graph(report)
        for mode in ('c','cpp'):
            for key,value in (('target_bytes',base['target_bytes'][:2]),('third_callers',[]),
                              ('third_target_mutation_detected',False),('wrong_predicate_graph_detected',False),
                              ('wrong_predicate_different_bytes',0),('wrong_predicate_different_bytes',True)):
                altered=copy.deepcopy(report)
                altered['profiles'][mode]['placed_observation']['cases']['candidate'][key]=value
                with self.subTest(mode=mode,key=key),self.assertRaisesRegex(ValueError,'fresh triple graph mismatch'):
                    p.validate_graph(altered)

    def test_stock_report_and_identity_fail_closed(self):
        valid=stock_report(); p.validate_gate(valid)
        for field,value in (('passed',False),('flashable',True),('excluded_read',True),
                            ('candidate_bytes_read',1),('results',[])):
            altered=copy.deepcopy(valid); altered[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError): p.validate_gate(altered)
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); f=root/'object'; f.write_bytes(b'original')
            pins={'object':hashlib.sha256(b'original').hexdigest()}; p.verify_files(root,pins)
            f.write_bytes(b'altered')
            with self.assertRaisesRegex(ValueError,'file identity'): p.verify_files(root,pins)
            f.unlink()
            with self.assertRaises(FileNotFoundError): p.verify_files(root,pins)

    def test_cli_status_distinguishes_success_from_failure(self):
        with contextlib.redirect_stdout(io.StringIO()):
            with patch.object(p,'experiment',return_value={'passed':False,'isolated_checks_passed':True}):
                self.assertEqual(p.main(),0)
            with patch.object(p,'experiment',side_effect=ValueError('bad')):
                self.assertEqual(p.main(),1)
            with patch.object(p,'experiment',return_value={'passed':False}):
                self.assertEqual(p.main(),1)

    def test_baseline_restored_when_graph_raises(self):
        previous=p.owner.BASELINE
        def fails():
            self.assertNotEqual(p.owner.BASELINE,previous)
            self.assertEqual(p.owner.BASELINE.name,'stock')
            self.assertTrue(p.owner.BASELINE.parent.is_dir())
            raise ValueError('forced graph failure')
        completed=SimpleNamespace(returncode=0,stdout=json.dumps(stock_report()),stderr='')
        with patch.object(p,'verify_files'),patch.object(p,'digest',return_value='synthetic'), \
             patch.object(p.v,'PINS',{}),patch.object(p.subprocess,'run',return_value=completed), \
             patch.object(p.graph,'experiment',side_effect=fails):
            with self.assertRaisesRegex(ValueError,'forced graph failure'): p.experiment()
        self.assertEqual(p.owner.BASELINE,previous)

if __name__=='__main__': unittest.main()
