#!/usr/bin/env python3
import importlib.util,json,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('multi',Path(__file__).with_name('tx_multicall_clobber.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class MultiTest(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  raw=Path(__file__).with_name('tx_difference_fixture.json').read_bytes();d=json.loads(raw.decode('utf-8'))
  cls.a,cls.b,_=m.entry.m.construct(m.entry.m.BIN.read_bytes(),d);cls.engine,_=m.patched_engine()
 def run_case(self,actions):
  return m.entry.compare(self.a,self.b,7,0,0,[],engine=self.engine,stub_override=actions)
 def test_two_calls_and_saved_ra_change(self):
  out=self.run_case([m.action(0),m.action(1,{8:1},[(0x2000d01c,4,0x1000)])])
  self.assertEqual(len(out['calls']),2);self.assertEqual(out['boundary'],'opaque_tail');self.assertEqual(out['registers'][1],0x1000)
 def test_clobber_changes_second_path(self):
  out=self.run_case([m.action(0,{18:0})]);self.assertEqual(out['boundary'],'opaque_return');self.assertEqual(len(out['calls']),1)
 def test_provider_retargets_second_call(self):
  first=m.action(0,writes=[(0x4013c,4,0x87654320)])
  second=dict(m.action(1),target=0x87654320)
  out=self.run_case([first,second]);self.assertEqual(len(out['calls']),2);self.assertEqual(out['boundary'],'opaque_tail')
  with self.assertRaises(ValueError):self.run_case([first,m.action(1)])
 def test_live_sp_is_used_on_tail(self):
  out=self.run_case([m.action(1,{2:0x2000d004})])
  self.assertEqual(out['boundary'],'opaque_tail');self.assertEqual(out['registers'][2],0x2000d024)
 def test_reject_invalid_register(self):
  for reg in (0,1,10,32):
   with self.subTest(reg=reg), self.assertRaises(ValueError):self.run_case([m.action(1,{reg:1})])
 def test_reject_mutated_candidate(self):
  b=bytearray(self.b);b[0x8a7e-m.entry.m.START]^=1
  with self.assertRaises(ValueError):m.entry.compare(self.a,b,7,0,0,[],engine=self.engine,stub_override=[m.action(1)])
if __name__=='__main__':unittest.main()
