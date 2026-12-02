#!/usr/bin/env python3
"""Controls for saved-object audit; selected local build files required."""
import copy
from pathlib import Path
import runpy
import tempfile
import unittest
import audit_saved_callers as audit

ROOT=Path(__file__).resolve().parents[2]
OBJECT_ROOT=ROOT/'experiments/tsl9-v4160-flash-image-integration/build/source-integrated-26913b544c8c44a198847a7252bf5280'
PARSER=ROOT/'experiments/v4160-six-leaf-aggregate/run-01/tree/src/native/tx_candidate/postpass/elf32.py'

class TestAudit(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  audit.pinned(PARSER,audit.PARSER_SHA)
  cls.elf=runpy.run_path(str(PARSER))['ELF']
 def test_all_objects(self):
  for lang in ('c','cpp'):
   for i,(name,digest,section,offset) in enumerate(audit.OBJECTS):
    path=OBJECT_ROOT/lang/name
    audit.pinned(path,digest)
    audit.check(self.elf(path),section,offset,i==2)
 def test_relocation_type_and_target(self):
  name,_,section,offset=audit.OBJECTS[0]
  obj=self.elf(OBJECT_ROOT/'c'/name)
  relocation=next(r for r in obj.relocations if r['symbol']['name']==audit.NAME)
  relocation['type']=0
  with self.assertRaisesRegex(ValueError,'caller relocation'):
   audit.check(obj,section,offset,False)
  obj=self.elf(OBJECT_ROOT/'c'/name)
  relocation=next(r for r in obj.relocations if r['symbol']['name']==audit.NAME)
  relocation['symbol']=copy.copy(relocation['symbol'])
  relocation['symbol']['name']='other'
  with self.assertRaisesRegex(ValueError,'caller relocation'):
   audit.check(obj,section,offset,False)
 def test_provider_and_pin(self):
  name,digest,section,offset=audit.OBJECTS[2]
  path=OBJECT_ROOT/'c'/name
  obj=self.elf(path)
  next(r for r in obj.relocations if r['owner']==section)['addend']+=1
  with self.assertRaisesRegex(ValueError,'provider relocation'):
   audit.check(obj,section,offset,True)
  with tempfile.TemporaryDirectory() as temp:
   fake=Path(temp)/name
   data=bytearray(path.read_bytes());data[-1]^=1;fake.write_bytes(data)
   with self.assertRaisesRegex(ValueError,'input identity'):
    audit.pinned(fake,digest)

if __name__=='__main__': unittest.main()
