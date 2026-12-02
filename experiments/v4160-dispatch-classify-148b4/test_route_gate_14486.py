#!/usr/bin/env python3
"""Exercise original command gate with downstream synthetic shared state."""
import hashlib
import importlib.util
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,HERE/path)
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

route=load('route14486','route_gate_14486.py')
header=load('header14486','header_gate_147e4.py')
value=load('value14486','value_dispatch_14800.py')
combo=load('combo14486','test_calls_loop_composition.py')
model=load('image14486','test_iteration.py')

class Route(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        image=model.IMAGE.read_bytes()
        if len(image)!=76800 or hashlib.sha256(image).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('image identity')
        cls.code=image[0x14486-0x8000:0x14498-0x8000]
        if cls.code!=route.CODE: raise ValueError('instruction identity')
        combo.CallsLoop.setUpClass()

    def test_all_low_halfword_commands(self):
        mem={0x1000:255}
        for command in range(65536):
            for length in (0,1,2,0xffffffff):
                pc,regs,reads=route.run(self.code,command,0x1000,length,mem)
                want=0x14098 if command!=192 else 0x14498 if length==1 else 0x147e4
                self.assertEqual(pc,want)
                self.assertEqual(reads,[(0x1000,255)] if command==192 else [])
                if command==192: self.assertEqual(regs[15],255)
        self.assertEqual(route.run(self.code,0x100c0,0x1000,2,mem)[0],0x14098)

    def test_every_header_byte_and_missing_read(self):
        for b in range(256):
            pc,r,reads=route.run(self.code,192,0xffffffff,2,{0xffffffff:b})
            self.assertEqual((pc,r[15],reads),(0x147e4,b,[(0xffffffff,b)]))
        self.assertEqual(route.run(self.code,0,0,2,{})[0],0x14098)
        with self.assertRaises(KeyError): route.run(self.code,192,0,2,{})
        with self.assertRaises(ValueError): route.run(self.code[:5],0,0,2,{})
        changed=bytearray(self.code); changed[3]^=1
        self.assertNotEqual(route.run(changed,192,0,2,{0:255})[0],0x147e4)
        self.assertEqual(route.run(changed,208,0,2,{0:255})[0],0x147e4)

    def test_route_through_direct_and_indirect_boundaries(self):
        s0=0x20001000; sp=0x20002000
        original={s0:255,s0+1:255,s0+2:1,s0+3:0,s0+4:0,s0+5:8}
        combo.three.put32(original,0x40048,0x12345)
        def run_case(change):
            pc,r,reads=route.run(self.code,192,s0,6,original)
            self.assertEqual((pc,reads),(0x147e4,[(s0,255)]))
            def direct(call,ram):
                target,ret,a0,a1,x0,x1,x2,xsp=call
                if change and ret==0x14800: ram[s0+2]=0; ram[s0+3]=16
                return {10:a0,11:a1,8:x0,9:x1,18:x2,2:xsp}
            pc,r,mem,header_reads,calls=header.run(header.CODE,r[15],r[8],0x1234,r[18],sp,original,direct)
            self.assertEqual((pc,header_reads,len(calls)),(0x14800,[(s0+1,255)],2))
            target,selector,selector_reads=value.run(value.CODE,r[8],mem)
            if target!=0x14848: return target,selector,selector_reads,[]
            def indirect(target,ret,args,s2,s3,ram): return s2,s3
            c=combo.CallsLoop
            _,calls,result=combo.compose(c.first,c.tail,c.gate,c.body,r[18],r[2],r[8],mem,indirect)
            self.assertEqual((result[0],result[1]),('exit',2))
            return target,selector,selector_reads,calls
        target,selector,reads,calls=run_case(False)
        self.assertEqual((target,selector,reads,len(calls)),(0x14848,1,[(s0+2,1)],3))
        self.assertEqual(run_case(True),(0x1482e,0x1000,[(s0+2,0x1000)],[]))

if __name__=='__main__': unittest.main()
