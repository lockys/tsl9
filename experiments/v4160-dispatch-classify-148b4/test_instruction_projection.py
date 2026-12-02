#!/usr/bin/env python3
"""Compare a restricted original-instruction interpreter with the C-test oracle."""
import hashlib
import importlib.util
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

machine = load('machine148b4', 'instruction_projection.py')
model = load('model148b4', 'test_iteration.py')

class InstructionProjection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = model.IMAGE.read_bytes()
        if hashlib.sha256(data).hexdigest() != '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667':
            raise ValueError('image identity')
        cls.code = data[0x148b4-0x8000:0x1491a-0x8000]
        if cls.code.hex() != model.CODE:
            raise ValueError('instruction identity')

    def test_all_halfwords_and_varied_registers(self):
        for x in range(65536):
            args = (0xfffffff0,(x*0x10001)&model.MASK,(x^0xffffff80)&model.MASK,
                    (x+255)&model.MASK,(x*17)&model.MASK,(x^0xffffffff)&model.MASK,
                    2047,4096,8192,x)
            self.assertEqual(machine.run(self.code,args),model.oracle(args),hex(x))
        state=0x625c1234
        for i in range(4096):
            values=[]
            for _ in range(10):
                state=(1664525*state+1013904223)&model.MASK
                values.append(state)
            values[8]=values[7] if i&1 else values[8]
            values[9]&=65535
            values[6]=(values[9],max(0,values[9]-1),65535,0)[i&3]
            self.assertEqual(machine.run(self.code,values),model.oracle(values),str(i))

    def test_branch_mutation_and_invalid_instruction(self):
        args=(0x20001000,0x20002000,0,1,2,3,10,0,0,10)
        self.assertEqual(machine.run(self.code,args),model.oracle(args))
        altered=bytearray(self.code)
        # Change bltu to bgeu; unsupported branch is rejected rather than accepted.
        altered[0x148c0-0x148b4+1] ^= 0x10
        with self.assertRaises(ValueError): machine.run(altered,args)
        altered=bytearray(self.code)
        # Valid ADDI immediate change: decoded store address must change.
        altered[0x148c8-0x148b4+3] ^= 1
        self.assertNotEqual(machine.run(altered,args),model.oracle(args))
        altered=bytearray(self.code)
        # Place an SH at the LHU position: reject an event before the read.
        altered[0x148bc-0x148b4:0x148c0-0x148b4]=self.code[0x148d0-0x148b4:0x148d4-0x148b4]
        with self.assertRaisesRegex(ValueError,'store ordering'): machine.run(altered,args)
        altered=bytearray(self.code); altered[0]=0
        with self.assertRaises(ValueError): machine.run(altered,args)
        with self.assertRaises(ValueError): machine.run(self.code[:4],args)

if __name__ == '__main__': unittest.main()
