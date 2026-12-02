#!/usr/bin/env python3
"""Check all halfwords in the post-call 0x14800 dispatch projection."""
import hashlib
import importlib.util
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,HERE/path)
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

branch=load('branch14800','value_dispatch_14800.py')
combo=load('combo14800','test_calls_loop_composition.py')
model=load('image14800','test_iteration.py')

class Dispatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=model.IMAGE.read_bytes()
        if len(data)!=76800 or hashlib.sha256(data).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('image identity')
        cls.code=data[0x14800-0x8000:0x14812-0x8000]
        if cls.code!=branch.CODE: raise ValueError('code identity')
        combo.CallsLoop.setUpClass()

    def test_all_halfwords(self):
        mem={0x1002:0,0x1003:0}
        for value in range(65536):
            mem[0x1002]=value&255; mem[0x1003]=value>>8
            want=0x14812 if value==0 else 0x1482e if value==0x1000 else 0x14838 if value==0x2000 else 0x14848
            self.assertEqual(branch.run(self.code,0x1000,mem),(want,value,[(0x1002,value)]))

    def test_wrap_missing_and_instruction_mutation(self):
        self.assertEqual(branch.run(self.code,0xfffffffe,{0:1,1:0}),(0x14848,1,[(0,1)]))
        with self.assertRaises(KeyError): branch.run(self.code,0xfffffffe,{0:1})
        with self.assertRaises(ValueError): branch.run(self.code[:5],0,{2:0,3:0})
        changed=bytearray(self.code); changed[0x14806-0x14800+1]^=1
        with self.assertRaises(ValueError): branch.run(changed,0,{2:0,3:16})

    def test_branch_controls_entry_to_existing_composition(self):
        cls=combo.CallsLoop; sp=0x20001000; s0=sp+0x200
        for value,want_calls in ((0,False),(0x1000,False),(0x2000,False),(1,True),(65535,True)):
            mem={}; combo.three.put32(mem,0x40048,0x12345)
            combo.shared.put16(mem,s0+2,value)
            target,_,_=branch.run(self.code,s0,mem)
            seen=[]
            def callback(target,ret,args,s2,s3,ram):
                seen.append(ret); return 0,s3
            if target==0x14848:
                combo.compose(cls.first,cls.tail,cls.gate,cls.body,6,sp,s0,mem,callback)
            self.assertEqual(bool(seen),want_calls)
            self.assertEqual(len(seen),3 if want_calls else 0)

if __name__=='__main__': unittest.main()
