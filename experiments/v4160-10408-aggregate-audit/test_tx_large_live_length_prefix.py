#!/usr/bin/env python3
import importlib.util, unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('prefix',Path(__file__).with_name('tx_large_live_length_prefix.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class PrefixTest(unittest.TestCase):
 def test_zero_exits_but_wide_reaches_budget(self):
  self.assertEqual(m.run(0)['boundary'],'opaque_tail')
  o=m.run(65536);self.assertEqual(o['boundary'],'budget')
  self.assertGreaterEqual(sum(pc==0x8b10 for pc,*_ in o['trace']),2)
 def test_live_s0_keeps_full_width(self):
  for value in (65536,65537,0xffffffff):
   with self.subTest(value=value):self.assertEqual(m.run(value)['registers'][8],value)
 def test_without_budget_override_exhaustion_raises(self):
  engine,_=m.multi.patched_engine()
  code=m.multi.entry.m.BIN.read_bytes()[m.multi.entry.m.START-0x8000:m.multi.entry.m.END-0x8000]
  with self.assertRaisesRegex(ValueError,'instruction budget exhausted'):
   engine.execute(code,[0]*32,{},limit=1)
if __name__=='__main__':unittest.main()
