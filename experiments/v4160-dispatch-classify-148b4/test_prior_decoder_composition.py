#!/usr/bin/env python3
"""Compare continuous projection with the two earlier independently structured decoders.

Both use supplied halfword values, successful memory events, RV32 wraparound,
and no traps or device effects. This is a consistency check, not a CPU oracle.
"""
import hashlib
import importlib.util
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'v4160-dispatch-148b4-model'

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

current = load('continuous148', HERE / 'instruction_projection.py')
model = load('oracle148', HERE / 'test_iteration.py')
first = load('first148', OLD / 'machine.py')
second = load('second148', OLD / 'class_machine.py')


def composed(code, args):
    # The earlier classifier does not track a3; only compose its original tail.
    if code[0x24:] != bytes.fromhex(model.CODE)[0x24:]:
        raise ValueError('classifier mutation outside composition contract')
    sp,s0,a2,a3,a4,a5,limit,mask1,mask2,value = args
    values = (limit,0,a2,a3,s0,sp,0,0)
    regs,pc,read,addr,val,wrote = first.run(code[:0x2a], values, value)
    a3 = regs[3]
    a2 = regs[2]
    if pc == 0x148de:
        if wrote: raise ValueError('unexpected first-fragment store before classifier')
        inputs=(regs[1],a2,a4,a5,mask1,mask2,sp,regs[6],regs[7])
        result,pc,addr,val,wrote=second.run(code[0x24:],inputs)
        a2,a4,a5=result[1],result[2],result[3]
    return [read,wrote,addr,val,a2,a3,a4,a5,pc]


class PriorDecoderComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=model.IMAGE.read_bytes()
        if hashlib.sha256(data).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667':
            raise ValueError('image identity')
        cls.code=data[0x148b4-0x8000:0x1491a-0x8000]
        if cls.code.hex()!=model.CODE: raise ValueError('instruction identity')

    def test_composition(self):
        # Vary threshold independently and include coincident and disjoint masks.
        for value in range(65536):
            args=(0xfffffff0,(value*0x10001)&model.MASK,(value^0xffffff80)&model.MASK,
                  (value+255)&model.MASK,(value*17)&model.MASK,(value^0xffffffff)&model.MASK,
                  (0,2047,value,65535)[value&3],4096,(4096,8192)[value&1],value)
            self.assertEqual(current.run(self.code,args),composed(self.code,args),hex(value))

    def test_supported_instruction_mutation(self):
        args=(0x20001000,0x20002000,0,1,2,3,10,0,0,10)
        code=bytearray(self.code)
        code[0x148c8-0x148b4+3]^=1
        self.assertEqual(current.run(code,args),composed(code,args))
        self.assertNotEqual(current.run(code,args),model.oracle(args))
        code=bytearray(self.code); code[0x14904-0x148b4+1]^=0x80
        with self.assertRaises(ValueError): composed(code,args)

if __name__ == '__main__': unittest.main()
