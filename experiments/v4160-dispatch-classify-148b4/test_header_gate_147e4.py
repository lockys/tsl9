#!/usr/bin/env python3
"""Test 0x147e4 header checks and direct-call effects on synthetic memory."""
import hashlib
import importlib.util
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,HERE/path)
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

gate=load('gate147e4','header_gate_147e4.py')
value=load('value147e4','value_dispatch_14800.py')
combo=load('combo147e4','test_calls_loop_composition.py')
model=load('image147e4','test_iteration.py')


def preserved(call,mem):
    _,_,a0,a1,s0,s1,s2,sp=call
    return {10:a0,11:a1,8:s0,9:s1,18:s2,2:sp}


class Header(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=model.IMAGE.read_bytes()
        if len(data)!=76800 or hashlib.sha256(data).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('image identity')
        cls.code=data[0x147e4-0x8000:0x14800-0x8000]
        if cls.code!=gate.CODE or data[0x14800-0x8000:0x14812-0x8000]!=value.CODE: raise ValueError('code identity')
        combo.CallsLoop.setUpClass()

    def test_all_header_pairs_and_call_order(self):
        for first in range(256):
            for second in range(256):
                pc,_,_,reads,calls=gate.run(self.code,first,0x1000,0x3456,17,0x2000,{0x1001:second},preserved)
                self.assertEqual(pc,gate.END if first==second==255 else gate.REJECT)
                self.assertEqual(reads,[(0x1001,second)] if first==255 else [])
                self.assertEqual(calls,[(0x13ba6,0x147fc,0x3456,2,0x1000,0x3456,17,0x2000),(0x1070a,0x14800,0x3456,2,0x1000,0x3456,17,0x2000)] if first==second==255 else [])

    def test_second_call_changes_selector_and_registers(self):
        mem={0x1001:255,0x3002:0,0x3003:0}; seen=[]
        def callback(call,ram):
            seen.append(call)
            result=preserved(call,ram)
            if call[1]==0x147fc:
                result[10]=0xaabbccdd; result[11]=0x76543210; result[8]=0x3000; result[18]=514
            else:
                self.assertEqual(call[2:4],(0xaabbccdd,0x76543210))
                ram[0x3002]=1; ram[0x3003]=0
            return result
        pc,r,after,reads,calls=gate.run(self.code,255,0x1000,0x1111,6,0x2000,mem,callback)
        self.assertEqual((pc,r[8],r[18]),(gate.END,0x3000,514))
        self.assertEqual(value.run(value.CODE,r[8],after),(0x14848,1,[(0x3002,1)]))
        combo.three.put32(after,0x40048,0x12345)
        def provider(target,ret,args,s2,s3,ram): return 0,s3
        cls=combo.CallsLoop
        _,indirect,result=combo.compose(cls.first,cls.tail,cls.gate,cls.body,r[18],r[2],r[8],after,provider)
        self.assertEqual((len(indirect),result[0],result[1]),(3,'exit',0))
        self.assertEqual((len(calls),len(seen),reads),(2,2,[(0x1001,255)]))

    def test_rejection_missing_and_mutation(self):
        with self.assertRaises(KeyError): gate.run(self.code,255,0x1000,0,0,0,{},preserved)
        self.assertEqual(gate.run(self.code,0,0x1000,0,0,0,{},preserved)[0],gate.REJECT)
        altered=bytearray(self.code); altered[4+1]^=1
        with self.assertRaises(ValueError): gate.run(altered,0,0,0,0,0,{},preserved)
        with self.assertRaises(ValueError): gate.run(self.code[:5],255,0,0,0,0,{},preserved)
        with self.assertRaises(ValueError): gate.run(self.code,255,0,0,0,0,{1:255},lambda c,m:{})

if __name__=='__main__': unittest.main()
