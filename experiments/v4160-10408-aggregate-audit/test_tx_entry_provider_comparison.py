#!/usr/bin/env python3
import importlib.util,json,os,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('txentry',Path(__file__).with_name('tx_entry_provider_comparison.py')); t=importlib.util.module_from_spec(s);s.loader.exec_module(t)
class EntryTest(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  raw=(Path(os.environ['TEMP'])/'tsl9-10408-byte-diff.json').read_bytes();d=json.loads(raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8'))
  cls.a,cls.b,_=t.m.construct(t.m.BIN.read_bytes(),d)
 def test_admission_and_provider_writes(self):
  out=t.compare(self.a,self.b,1,0,1,[(0x20008000,1,0xaa)])
  self.assertEqual(out['boundary'],'opaque_tail');self.assertEqual(out['memory'][0x2000b197],0xaa)
  self.assertEqual(len(out['calls']),1)
 def test_second_call_is_not_emulated(self):
  out=t.compare(self.a,self.b,1,0,0,[])
  self.assertEqual(out['boundary'],'opaque_call');self.assertEqual(out['pc'],0x8ab4);self.assertEqual(len(out['calls']),1)
 def test_sentinel_and_too_long(self):
  for n,case in ((1,1),(1040,0)):
   out=t.compare(self.a,self.b,n,case,1,[]);self.assertEqual(out['boundary'],'opaque_return');self.assertEqual(len(out['calls']),0)
 def test_mutation_rejected(self):
  b=bytearray(self.b);b[0x8a76-t.m.START]^=1
  with self.assertRaises(ValueError):t.compare(self.a,b,1,0,1,[])
if __name__=='__main__':unittest.main()
