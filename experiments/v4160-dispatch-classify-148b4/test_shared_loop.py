#!/usr/bin/env python3
"""Stitched original instruction projection with synthetic shared byte memory.

Starts at the already-initialized loop gate, not dispatcher entry. Successful
ordinary byte accesses are assumed; no alignment faults, calls, interrupts,
MMIO, or register corruption are simulated. A finite cap is not a proof of
runtime reachability or an infinite loop.
"""
import hashlib
import importlib.util
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent

def load(name, path):
    spec=importlib.util.spec_from_file_location(name,HERE/path)
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

machine=load('class_machine_shared','instruction_projection.py')
model=load('class_test_shared','test_iteration.py')
prefix=load('class_prefix_shared','prefix_projection.py')
M=0xffffffff
GATE=bytes.fromhex('63632603')


def gate(code, a2, s2):
    if len(code)!=4: raise ValueError('gate length')
    w=int.from_bytes(code,'little')
    if (w&127, (w>>12)&7, (w>>15)&31, (w>>20)&31)!=(0x63,6,12,18):
        raise ValueError('gate encoding')
    off=(((w>>31)&1)<<12 | ((w>>7)&1)<<11 | ((w>>25)&63)<<5 | ((w>>8)&15)<<1)
    return (0x1488e+machine.signed(off,13))&M if a2<s2 else 0x14892


def put16(mem, addr, val):
    mem[addr&M]=val&255
    mem[(addr+1)&M]=(val>>8)&255


def get16(mem, addr):
    return mem[addr&M] | (mem[(addr+1)&M]<<8)


def trace(code, gate_bytes, length, sp, s0, initial, cap=257, return_s2=None):
    if not 0<=length<=65535: raise ValueError('length')
    before_call=((length-2)<<16)&M
    # Provider return is supplied, defaulting to the value presented on entry.
    after_call=before_call if return_s2 is None else return_s2
    _,regs,_=prefix.run(prefix.CODE,length,sp,0x40048,after_call)
    return trace_bound(code,gate_bytes,regs[0],sp,s0,initial,cap)


def trace_bound(code,gate_bytes,bound,sp,s0,initial,cap=257):
    mem=dict(initial)
    a2=a3=a4=a5=0
    events=[]
    for _ in range(cap):
        target=gate(gate_bytes,a2,bound)
        if target==0x14892: return 'exit',bound,events,mem,(a2,a3,a4,a5)
        if target!=0x148b4: raise ValueError('unexpected gate destination')
        read=(s0+2*((a2+1)&M))&M
        value=get16(mem,read)
        args=(sp,s0,a2,a3,a4,a5,2047,4096,8192,value)
        out=machine.run(code,args)
        if out!=model.oracle(args) or out[0]!=read: raise ValueError('projection mismatch')
        events.append(('read',read,value))
        if out[1]:
            put16(mem,out[2],out[3]); events.append(('write',out[2],out[3]))
        a2,a3,a4,a5=out[4:8]
    target=gate(gate_bytes,a2,bound)
    if target==0x14892: return 'exit',bound,events,mem,(a2,a3,a4,a5)
    if target!=0x148b4: raise ValueError('unexpected gate destination')
    return 'capped',bound,events,mem,(a2,a3,a4,a5)


class SharedLoop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=model.IMAGE.read_bytes()
        if len(data)!=76800 or hashlib.sha256(data).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667':
            raise ValueError('image identity')
        cls.code=data[0x148b4-0x8000:0x1491a-0x8000]
        cls.gate=data[0x1488e-0x8000:0x14892-0x8000]
        if (cls.code.hex()!=model.CODE or cls.gate!=GATE or
            data[0x1486a-0x8000:0x1488e-0x8000]!=prefix.CODE):
            raise ValueError('code identity')

    def test_lengths_512_513_514(self):
        s0=0x20001000; mem={}
        for i in range(1,257): put16(mem,s0+2*i,0x0800)
        for length,expected,bound in ((512,'exit',255),(513,'exit',255),(514,'capped',256)):
            status,n,events,_,state=trace(self.code,self.gate,length,0x20004000,s0,mem)
            self.assertEqual((status,n),(expected,bound))
            self.assertEqual(len(events),255 if bound==255 else 257)
            self.assertEqual(state[0],255 if bound==255 else 1)
            if bound==256:
                self.assertEqual([events[0][1],events[255][1],events[256][1]],
                                 [s0+2,s0+512,s0+2])

    def test_store_changes_next_source_read(self):
        s0=0x20001000; sp=s0-20; mem={}
        put16(mem,s0+2,0x1000); put16(mem,s0+4,0x2000)
        status,bound,events,after,_=trace(self.code,self.gate,6,sp,s0,mem)
        self.assertEqual((status,bound),('exit',2))
        self.assertEqual(events[:3],[('read',s0+2,0x1000),('write',s0+4,0x1000),('read',s0+4,0x1000)])
        self.assertEqual(get16(after,s0+4),0x1000)

    def test_exact_cap_checks_final_gate(self):
        mem={}; put16(mem,0x2002,0x0800); put16(mem,0x2004,0x0800)
        for cap,expected in ((0,'capped'),(1,'capped'),(2,'exit'),(3,'exit')):
            result=trace(self.code,self.gate,6,0x1000,0x2000,mem,cap=cap)
            self.assertEqual((result[0],result[4][0]),(expected,min(cap,2)))
        self.assertEqual(trace(self.code,self.gate,2,0x1000,0x2000,{},cap=0)[0],'exit')

    def test_provider_return_can_change_exit(self):
        status,bound,events,_,_=trace(self.code,self.gate,514,0x1000,0x2000,{},return_s2=0)
        self.assertEqual((status,bound,events),('exit',0,[]))

    def test_missing_data_and_gate_mutation(self):
        with self.assertRaises(KeyError): trace(self.code,self.gate,4,0x1000,0x2000,{})
        altered=bytearray(self.gate); altered[2]^=0x10
        with self.assertRaises(ValueError): gate(altered,0,1)
        altered=bytearray(self.gate); altered[1]^=1
        self.assertNotEqual(gate(altered,0,1),0x148b4)

if __name__=='__main__': unittest.main()
