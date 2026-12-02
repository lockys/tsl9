#!/usr/bin/env python3
"""Test three original indirect call boundaries with explicit provider stubs."""
import hashlib
import importlib.util
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,HERE/path)
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

three=load('three148','three_call_projection.py')
model=load('image148','test_iteration.py')

class ThreeCalls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        image=model.IMAGE.read_bytes()
        if hashlib.sha256(image).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('image identity')
        cls.code=image[0x14848-0x8000:0x1486a-0x8000]
        cls.tail=image[0x1486a-0x8000:0x1488e-0x8000]
        if cls.code!=three.CODE or cls.tail!=three.prefix.CODE: raise ValueError('code identity')

    def test_preserved_registers_and_call_order(self):
        for n in (0,1,2,3,4,512,513,514,65535,65536,0xffffffff):
            mem={}; three.put32(mem,0x40048,0x12345)
            def callback(target,ret,args,s2,s3,ram): return s2,s3
            reads,calls,regs,end,_,s3=three.run(self.code,self.tail,n,0xfffffff0,mem,callback)
            self.assertEqual(reads,[(0x40048,0x12345)]*3)
            self.assertEqual(calls,[(0x12344,0x1485a,0x20,0,112,n),
                                    (0x12344,0x14866,8,0,12,n),
                                    (0x12344,0x14876,0x14,0,12,((n-2)<<16)&0xffffffff)])
            self.assertEqual((regs[0],end,s3),(((n-2)&65535)>>1,0x1488e,0x40000))

    def test_provider_can_change_slot_and_callee_saved_registers(self):
        mem={}; three.put32(mem,0x40048,0x1111); three.put32(mem,0x50048,0x3333)
        def callback(target,ret,args,s2,s3,ram):
            if ret==0x1485a:
                three.put32(ram,0x40048,0x2223)
                return 9,s3
            if ret==0x14866: return 10,0x50000
            return 0x12340000,s3
        reads,calls,regs,_,_,s3=three.run(self.code,self.tail,20,0x2000,mem,callback)
        self.assertEqual(reads,[(0x40048,0x1111),(0x40048,0x2223),(0x50048,0x3333)])
        self.assertEqual([c[0] for c in calls],[0x1110,0x2222,0x3332])
        self.assertEqual([c[5] for c in calls],[20,9,8<<16])
        self.assertEqual((regs[0],s3),(0x91a,0x50000))

    def test_third_callback_precedes_bad_post_call_instruction(self):
        mem={}; three.put32(mem,0x40048,0x12345); seen=[]
        def callback(target,ret,args,s2,s3,ram):
            seen.append(ret)
            return s2,s3
        tail=bytearray(self.tail)
        tail[0x14876-0x1486a]=0
        with self.assertRaises(ValueError): three.run(self.code,tail,6,0x2000,mem,callback)
        self.assertEqual(seen,[0x1485a,0x14866,0x14876])

    def test_first_destination_aliases_pointer_slot(self):
        mem={}; three.put32(mem,0x40048,0x1111)
        def callback(target,ret,args,s2,s3,ram):
            if ret==0x1485a:
                # Hypothetical provider write through its destination pointer.
                three.put32(ram,args[0],0x2223)
            return s2,s3
        reads,calls,_,_,_,_=three.run(self.code,self.tail,20,0x40018,mem,callback)
        self.assertEqual(calls[0][2],0x40048)
        self.assertEqual([x[1] for x in reads],[0x1111,0x2223,0x2223])
        self.assertEqual([x[0] for x in calls],[0x1110,0x2222,0x2222])

    def test_missing_slot_and_mutation(self):
        def callback(target,ret,args,s2,s3,ram): return s2,s3
        with self.assertRaises(KeyError): three.run(self.code,self.tail,1,0,{},callback)
        code=bytearray(self.code); code[0]=0
        with self.assertRaises(ValueError): three.run(code,self.tail,1,0,{},callback)
        with self.assertRaises(ValueError): three.run(self.code[:5],self.tail,1,0,{},callback)
        code=bytearray(self.code); code[0x14850-0x14848+3]^=1
        mem={}; three.put32(mem,0x40048,0x12345)
        _,calls,_,_,_,_=three.run(code,self.tail,514,0x2000,mem,callback)
        self.assertNotEqual(calls[0][4],112)

if __name__=='__main__': unittest.main()
