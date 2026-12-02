import importlib.util, json, subprocess, sys, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('probe',HERE/'probe.py'); probe=importlib.util.module_from_spec(spec); spec.loader.exec_module(probe)
class TestProbe(unittest.TestCase):
    def test_matrix(self):
        p=subprocess.run([sys.executable]+(['-O'] if sys.flags.optimize else [])+['-B',str(HERE/'probe.py')],capture_output=True,text=True)
        self.assertEqual(p.returncode,1,p.stderr); x=json.loads(p.stdout)
        self.assertFalse(x['passed']); self.assertTrue(x['checks_passed'],x.get('error')); self.assertEqual(x['python_optimize'],sys.flags.optimize)
        self.assertEqual(len(x['cases']),22)
        for lang in ('c','cpp'):
            for mode in ('formal','diagnostic-relax'):
                cases={c['case']:c for c in x['cases'] if c['language']==lang and c['mode']==mode}
                self.assertEqual(cases['split']['caller'],'eff03ff9'); self.assertEqual(cases['split']['target'],'0x10402')
                self.assertEqual(cases['split']['retained'],cases['unsplit']['retained'])
                self.assertEqual(cases['split']['leaf_matches_reference'],mode=='diagnostic-relax')
                self.assertEqual(cases['wrong_target']['target'],'0x10404'); self.assertFalse(cases['wrong_target']['caller_matches_reference']); self.assertFalse(cases['wrong_target']['leaf_matches_reference'])
                missing=cases['missing_witness']; self.assertFalse(missing['link_success']); self.assertIn('undefined hidden symbol: tsl9_witness_10402',missing['diagnostic']); self.assertNotIn('overlaps with .retained',missing['diagnostic'])
                self.assertFalse(cases['duplicate']['link_success'])
                if mode=='formal': self.assertFalse(cases['original_layout_conflict']['link_success'])
    def test_negative_guards(self):
        diagnostic='undefined hidden symbol: tsl9_witness_10402'
        probe.check_negative('missing_witness',diagnostic)
        with self.assertRaises(ValueError): probe.check_negative('missing_witness','other error')
        with self.assertRaises(ValueError): probe.check_negative('missing_witness',diagnostic+'\nsection .leaf file range overlaps with .retained')
        ref=b'\0'*0x8402+b'abcdef'
        self.assertTrue(probe.leaf_matches_reference(0x10402,b'abcdef',ref))
        self.assertFalse(probe.leaf_matches_reference(0x10404,b'abcdef',ref))
        self.assertFalse(probe.leaf_matches_reference(0x10402,b'abcdeg',ref))
    def test_jal_and_truncation(self):
        self.assertEqual(probe.jal(bytes.fromhex('eff03ff9'),0x10470),0x10402)
        with self.assertRaises(ValueError): probe.jal(b'\0'*4,0x10470)
        with self.assertRaises(ValueError): probe.section(b'\x7fELF','.leaf')
if __name__=='__main__': unittest.main()
