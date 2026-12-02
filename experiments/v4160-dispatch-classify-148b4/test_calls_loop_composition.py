#!/usr/bin/env python3
"""Connect three decoded provider boundaries to the shared-memory loop.

Provider callbacks are synthetic and return normally with stable sp and s0;
the code does not execute actual provider routines, traps, or interrupts.
"""
import hashlib
import importlib.util
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,HERE/path)
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

three=load('three_combo','three_call_projection.py')
shared=load('shared_combo','test_shared_loop.py')
model=load('image_combo','test_iteration.py')


def compose(first,tail,gate,body,length,sp,s0,memory,callback,cap=257):
    reads,calls,regs,end,mem,_=three.run(first,tail,length,sp,memory,callback)
    if end!=0x1488e: raise ValueError('unexpected prefix end')
    if regs[1:]!=(0,0,0,0,2047,4096,8192): raise ValueError('unexpected loop setup')
    return reads,calls,shared.trace_bound(body,gate,regs[0],sp,s0,mem,cap)


class CallsLoop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=model.IMAGE.read_bytes()
        if len(data)!=76800 or hashlib.sha256(data).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('image identity')
        cls.first=data[0x14848-0x8000:0x1486a-0x8000]
        cls.tail=data[0x1486a-0x8000:0x1488e-0x8000]
        cls.gate=data[0x1488e-0x8000:0x14892-0x8000]
        cls.body=data[0x148b4-0x8000:0x1491a-0x8000]
        if cls.first!=three.CODE or cls.tail!=three.prefix.CODE or cls.gate!=shared.GATE or cls.body.hex()!=model.CODE: raise ValueError('code identity')

    def test_provider_fill_overwrites_source_before_loop(self):
        sp=0x20001000; s0=sp+46; mem={}
        three.put32(mem,0x40048,0x12345)
        shared.put16(mem,s0+2,0x1000); shared.put16(mem,s0+4,0x2000)
        def fill(target,ret,args,s2,s3,ram):
            dest,value,count=args
            for i in range(count): ram[(dest+i)&0xffffffff]=value&255
            return s2,s3
        reads,calls,result=compose(self.first,self.tail,self.gate,self.body,6,sp,s0,mem,fill)
        status,bound,events,_,counts=result
        self.assertEqual((status,bound),('exit',2))
        self.assertEqual([c[2:5] for c in calls],[(sp+48,0,112),(sp+24,0,12),(sp+36,0,12)])
        self.assertEqual([x for x in events if x[0]=='read'],[('read',s0+2,0),('read',s0+4,0)])
        self.assertEqual(counts,(2,2,0,0))
        self.assertEqual(reads,[(0x40048,0x12345)]*3)
        # Without the hypothetical fill, the same source yields distinct classes.
        def noop(target,ret,args,s2,s3,ram): return s2,s3
        _,_,other=compose(self.first,self.tail,self.gate,self.body,6,sp,s0,mem,noop)
        self.assertEqual([e[2] for e in other[2] if e[0]=='read'],[0x1000,0x2000])
        self.assertEqual(other[4],(2,0,1,1))

    def test_provider_s2_changes_gate(self):
        mem={}; three.put32(mem,0x40048,0x12345)
        def clobber(target,ret,args,s2,s3,ram): return (0 if ret==0x14876 else s2),s3
        _,calls,result=compose(self.first,self.tail,self.gate,self.body,514,0x2000,0x3000,mem,clobber)
        self.assertEqual((len(calls),result[0],result[1],result[2]),(3,'exit',0,[]))

if __name__=='__main__': unittest.main()
