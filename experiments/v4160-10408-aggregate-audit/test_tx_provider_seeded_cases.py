#!/usr/bin/env python3
import importlib.util,json,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('seeded',Path(__file__).with_name('tx_provider_seeded_cases.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class SeededTest(unittest.TestCase):
 def test_deterministic_and_retargeted(self):
  first=list(m.cases(0x4160,64));self.assertEqual(first,list(m.cases(0x4160,64)))
  redirected=[x for x in first if len(x[2][0]['writes'])==3];self.assertTrue(redirected)
  for _,_,actions in redirected:self.assertEqual(actions[1]['target'],actions[0]['writes'][-1][2])
 def test_mutated_instruction_rejected(self):
  d=json.loads(Path(__file__).with_name('tx_difference_fixture.json').read_text());a,b,_=m.multi.entry.m.construct(m.multi.entry.m.BIN.read_bytes(),d);engine,_=m.multi.patched_engine()
  _,n,actions=next(m.cases(0x4160,1));bad=bytearray(b);bad[0]^=1
  with self.assertRaises(ValueError):m.multi.entry.compare(a,bad,n,0,0,[],engine=engine,stub_override=actions)
if __name__=='__main__':unittest.main()
