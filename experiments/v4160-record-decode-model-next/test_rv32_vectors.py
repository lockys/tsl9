"""Hand-specified synthetic ISA vectors for the local bounded decoder.

The real-image hash is temporarily replaced in-process for these tests only;
no modified firmware is written or treated as original. Run these tests
sequentially in an isolated process: the override is process-global.
"""
import hashlib
import unittest

import rv32
import test_model as support


class IsaVectors(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.image = support.BIN.read_bytes()

    def execute_program(self, program, regs=None, budget=100, memory=None):
        if len(program) % 2 or len(program) > rv32.END-rv32.START:
            raise ValueError('invalid test program')
        # Valid c.nop filler is unsupported by this subset and must not execute.
        code = program + b'\x01\x00' * ((rv32.END-rv32.START-len(program))//2)
        image = bytearray(self.image)
        image[rv32.START-rv32.BASE:rv32.END-rv32.BASE] = code
        saved = rv32.SHA256
        try:
            rv32.SHA256 = hashlib.sha256(image).hexdigest()
            r = list(regs) if regs is not None else [0]*32
            r[1] = 0x101
            return rv32.execute(bytes(image),r,rv32.Memory() if memory is None else memory,budget)
        finally:
            rv32.SHA256 = saved

    def test_x0_write_discard_and_multiply_overflow(self):
        # addi zero,zero,1; addi a2,zero,0; mul s1,a0,a1; ret
        regs = [0]*32; regs[10] = 0xffffffff; regs[11] = 3
        out,pc,reason = self.execute_program(bytes.fromhex('13001000 13060000 b304b502 8280'),regs)
        self.assertEqual((out[0],out[12],out[9],pc,reason),(0,0,0xfffffffd,0x100,'ret'))

    def test_forward_unsigned_branch_operands_and_fallthrough(self):
        # bltu t0,t1,+8; addi a0,zero,7; ret
        code = bytes.fromhex('63e46200 13057000 8280')
        for a,b,expected in ((3,4,99),(4,3,7),(4,4,7),(0xffffffff,0,7),(0,0xffffffff,99)):
            regs = [0]*32; regs[5],regs[6],regs[10] = a,b,99
            out,pc,reason = self.execute_program(code,regs)
            self.assertEqual((out[10],pc,reason),(expected,0x100,'ret'))

    def test_negative_branch_repeats_and_stops(self):
        # addi t0,t0,-1; bltu zero,t0,-4; ret
        code = bytes.fromhex('9382f2ff e36e50fe 8280')
        regs = [0]*32; regs[5] = 2
        out,pc,reason = self.execute_program(code,regs,budget=5)
        self.assertEqual((out[5],pc,reason),(0,0x100,'ret'))
        with self.assertRaisesRegex(ValueError,'budget'):
            self.execute_program(code,regs,budget=4)

    def test_sign_immediates_and_compressed_branches(self):
        for code,input_value,expected in (('9305f5ff',0,0xffffffff),('9375f5ff',0x80000001,0x80000001),('9355f501',0x80000000,1)):
            regs=[0]*32; regs[10]=input_value
            with self.subTest(code=code):
                out,_,_=self.execute_program(bytes.fromhex(code+' 8280'),regs)
                self.assertEqual(out[11],expected)
        out,_,_=self.execute_program(bytes.fromhex('fd55 8280'))
        self.assertEqual(out[11],0xffffffff)
        # c.beqz/bnez a0,+6; c.li a1,1; ret; ret
        for op in ('19c1','19e1'):
            for a0 in (0,1):
                regs=[0]*32; regs[10]=a0
                out,_,_=self.execute_program(bytes.fromhex(op+' 8545 8280 8280'),regs)
                self.assertEqual(out[11],int((a0!=0) if op=='19c1' else (a0==0)))

    def test_memory_accesses_and_partial_failure(self):
        # lw x0,0(a0) still performs the read and preserves x0.
        regs=[0]*32; regs[10]=0x1000
        mem=rv32.Memory({0x1000:0x78,0x1001:0x56,0x1002:0x34,0x1003:0x12})
        out,_,_=self.execute_program(bytes.fromhex('03200500 8280'),regs,memory=mem)
        self.assertEqual((out[0],mem.events),(0,[('read',0x1000,4,0x12345678)]))
        # Successful synthetic unaligned wrapping read, not a hardware claim.
        regs=[0]*32; mem=rv32.Memory({0xffffffff:0x78,0:0x56,1:0x34,2:0x12})
        out,_,_=self.execute_program(bytes.fromhex('8325f5ff 8280'),regs,memory=mem)
        self.assertEqual((out[11],mem.events),(0x12345678,[('read',0xffffffff,4,0x12345678)]))
        regs[11]=0x123456ab; mem=rv32.Memory()
        with self.assertRaisesRegex(ValueError,'unsupported compressed'):
            self.execute_program(bytes.fromhex('a30fb5fe 0000'),regs,memory=mem)
        self.assertEqual(mem.events,[('write',0xffffffff,1,0xab)])
        self.assertEqual(mem.bytes[0xffffffff],0xab)

    def test_jump_skips_and_linear_boundary_policy(self):
        # jal zero,+8; addi a0,zero,7; ret
        regs=[0]*32; regs[10]=99
        out,pc,reason=self.execute_program(bytes.fromhex('6f008000 13057000 8280'),regs)
        self.assertEqual((out[10],pc,reason),(99,0x100,'ret'))
        # +2 is RV32C-aligned, but not a boundary in this model's linear sweep.
        with self.assertRaisesRegex(ValueError,'malformed instruction fetch'):
            self.execute_program(bytes.fromhex('6f002000 8280'))


if __name__ == '__main__': unittest.main()
