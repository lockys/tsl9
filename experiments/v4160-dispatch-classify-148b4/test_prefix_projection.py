#!/usr/bin/env python3
"""Check the original loop-prefix instructions with explicit provider returns."""
import hashlib
import importlib.util
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,HERE/path)
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

prefix=load('prefix148','prefix_projection.py')
model=load('test148','test_iteration.py')
shared=load('shared148','test_shared_loop.py')

class PrefixProjection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        image=model.IMAGE.read_bytes()
        if hashlib.sha256(image).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667':
            raise ValueError('image identity')
        cls.code=image[0x1486a-0x8000:0x1488e-0x8000]
        if cls.code!=prefix.CODE: raise ValueError('prefix identity')
        cls.body=image[0x148b4-0x8000:0x1491a-0x8000]
        cls.gate=image[0x1488e-0x8000:0x14892-0x8000]

    def test_preserved_s2_all_halfwords(self):
        for n in range(65536):
            pre=((n-2)<<16)&0xffffffff
            call,regs,pc=prefix.run(self.code,n,0xfffffff0,0x40049,pre)
            expected=(0x40048,0x14876,0x14,0,12,pre)
            self.assertEqual(call,expected,n)
            self.assertEqual(regs,(((n-2)&65535)>>1,0,0,0,0,2047,4096,8192),n)
            self.assertEqual(pc,0x1488e)

    def test_high_input_bits_and_wrapping_stack(self):
        for n in (0,1,2,3,0xffff,0x10000,0x10002,0xffffffff):
            before=((n-2)<<16)&0xffffffff
            call,regs,_=prefix.run(self.code,n,0xfffffff0,0xffffffff,before)
            self.assertEqual(call,(0xfffffffe,0x14876,0x14,0,12,before))
            self.assertEqual(regs[0],((n-2)&0xffff)>>1)

    def test_return_is_injected_not_assumed(self):
        for returned in (0,1,0x00020000,0xffffffff,0x12345678):
            call,regs,_=prefix.run(self.code,514,0x2000,0x40049,returned)
            self.assertEqual(call[-1],512<<16)
            self.assertEqual(regs[0],(returned>>16)>>1)
        # Same incoming length, changed provider return changes the loop bound.
        preserved=prefix.run(self.code,514,0x2000,0x40049,512<<16)[1][0]
        clobbered=prefix.run(self.code,514,0x2000,0x40049,0)[1][0]
        self.assertEqual((preserved,clobbered),(256,0))
        self.assertNotEqual(shared.gate(self.gate,0,preserved),shared.gate(self.gate,0,clobbered))

    def test_mutations_and_truncation(self):
        code=bytearray(self.code)
        # Legal SRLI s2,s2,1 -> SRLI s2,s2,2 changes result.
        code[0x1487a-0x1486a+2]^=0x30
        orig=prefix.run(self.code,514,0x2000,0x40049,512<<16)
        changed=prefix.run(code,514,0x2000,0x40049,512<<16)
        self.assertNotEqual(orig[1][0],changed[1][0])
        code=bytearray(self.code); code[0]=0
        with self.assertRaises(ValueError): prefix.run(code,514,0,0,0)
        with self.assertRaises(ValueError): prefix.run(self.code[:9],514,0,0,0)

if __name__=='__main__': unittest.main()
