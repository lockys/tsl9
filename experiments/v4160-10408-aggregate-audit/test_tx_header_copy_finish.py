#!/usr/bin/env python3
import importlib.util,json,os,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('x',Path(__file__).with_name('tx_header_copy_finish.py')); x=importlib.util.module_from_spec(s); s.loader.exec_module(x)

class HeaderTest(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  raw=(Path(os.environ['TEMP'])/'tsl9-10408-byte-diff.json').read_bytes(); d=json.loads(raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8'))
  cls.orig,cls.cand,_=x.comp.tail.m.construct(x.comp.tail.m.BIN.read_bytes(),d)
 def test_source_header_alias(self):
  initial,(_,_,mem,_)=x.exercise(self.orig,self.cand,2,0,0)
  dest=0x2000b192
  self.assertNotEqual(initial[dest],0x55)
  self.assertEqual((mem[dest+5],mem[dest+6]),(0x55,0x7f))
 def test_mutated_header(self):
  mutant=bytearray(self.cand); mutant[0x8af0-x.header.m.START]^=4
  with self.assertRaises((ValueError,KeyError)): x.exercise(self.orig,mutant,2,0,0)
 def test_zero_length(self):
  _,(_,_,mem,_)=x.exercise(self.orig,self.cand,0,1,0)
  dest=0x2000b192+1062
  self.assertEqual([mem[dest+i] for i in range(6)],[0x55,0x7f,0xa7,0,0,0xa7])
if __name__=='__main__':unittest.main()
