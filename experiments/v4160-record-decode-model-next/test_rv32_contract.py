"""Fail-closed checks for the bounded decoder, not a general CPU test."""
import hashlib
import unittest
import rv32
import test_model as support


class DecoderContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.image = support.BIN.read_bytes()
    def regs(self):
        r = [0]*32; r[1] = 0x12345679; r[3] = 0x1000-220; r[10] = 0x2000
        return r
    def test_return_budget_and_unchanged_input(self):
        regs = self.regs(); before = regs[:]; mem = rv32.Memory()
        with self.assertRaisesRegex(ValueError,'budget'): rv32.execute(self.image,regs,mem,5)
        self.assertEqual(mem.events,[('read',0x1000,4,0)])
        self.assertEqual(regs,before)
        mem = rv32.Memory(); out,pc,kind = rv32.execute(self.image,regs,mem,6)
        self.assertEqual((pc,kind),(0x12345678,'ret')); self.assertEqual(out[0],0)
        self.assertEqual(regs,before)
    def test_invalid_inputs(self):
        with self.assertRaisesRegex(ValueError,'hash'): rv32.execute(b'x',self.regs(),rv32.Memory())
        for bad in (None,[],[0]*31,[0]*31+[True],[1]+[0]*31):
            with self.subTest(regs=bad), self.assertRaises(ValueError): rv32.execute(self.image,bad,rv32.Memory())
        for bad in (0,-1,True,1.5):
            with self.subTest(budget=bad), self.assertRaises(ValueError): rv32.execute(self.image,self.regs(),rv32.Memory(),bad)
    def test_tail_and_partial_writes_on_budget(self):
        data = {0x1000:0,0x1001:6,0x1002:0x34,0x1003:0x12,0x1004:0x5a,0x2002:1}
        mem=rv32.Memory(data); _,pc,kind=rv32.execute(self.image,self.regs(),mem)
        self.assertEqual((pc,kind),(0x12a08,'tail'))
        writes = [e for e in mem.events if e[0]=='write']; self.assertEqual(len(writes),4)
        # Each budget stops before the next instruction. These expected events
        # follow the source-word reads and the three ordered byte stores in
        # the pinned 0xc6a8..0xc6e4 instruction slice, not a hardware trap.
        prefix = [('read',0x1000,4,0x12340600)]*3 + [('read',0x1004,4,0x5a)]
        stores = [('write',0x2004,1,0x34),('write',0x2005,1,0x12),('write',0x2006,1,0x5a)]
        for budget,count in ((16,0),(18,1),(20,2),(22,3)):
            with self.subTest(budget=budget):
                partial = rv32.Memory(data)
                with self.assertRaisesRegex(ValueError,'budget'): rv32.execute(self.image,self.regs(),partial,budget)
                self.assertEqual(partial.events,prefix+stores[:count])
                expected=dict(data)
                for _,address,_,value in stores[:count]: expected[address]=value
                self.assertEqual(partial.bytes,expected)
    def test_stop_registers_for_stable_disjoint_cases(self):
        # Independent, source-derived boundary expectations; these are not
        # firmware ABI claims and do not execute the tail provider.
        cases = (
            (0,0,0,0x85,1,'ret',(0x11111111,0x22222222,0x1000,0),None,None),
            (1,0,0,0x85,1,'ret',(0x11111111,0,0x1000,0),None,None),
            (1,1,0,0x85,0,'ret',(0x11111111,1,0x1000,0),(0x34,0x12,0x5a),None),
            (1,1,0,0x85,1,'tail',(0x11111111,1,3,0xaf),(0x34,0x12,0x5a),None),
            (1,0,1,0xfe,0,'ret',(100,0x80,0x1000,0),None,0xe4),
            (1,0,10,0xff,1,'tail',(100,0x80,3,0xaf),None,0xe4),
            (1,0,11,0x80,1,'tail',(100,0x80,3,0xaf),None,0x8a),
            (1,0,20,0xff,0,'ret',(100,0x80,0x1000,0),None,0xe4),
            (1,0,21,0xff,1,'tail',(20,0x80,3,0xaf),None,0x80),
        )
        for enabled,copy,d,old7,dispatch,kind,changed,copied,numeric in cases:
            with self.subTest(enabled=enabled,copy=copy,d=d,dispatch=dispatch):
                regs=[0]+[(0x70000000+i*0x10101)&rv32.MASK for i in range(1,32)]
                regs[1],regs[3],regs[10],regs[11] = 0x76543211,0x1000-220,0x2000,0xabcdef01
                regs[12:16]=[0x11111111,0x22222222,0x33333333,0x44444444]
                obj=[0x10,0x11,dispatch,0x13,0x14,0x15,0x16,old7,0xac]
                word=0x12340000|(enabled<<9)|(copy<<10)
                second=0x605a|(d<<8)
                data={0x1000+i:(word>>(8*i))&255 for i in range(4)}
                data.update({0x1004+i:(second>>(8*i))&255 for i in range(4)})
                data.update({0x2000+i:value for i,value in enumerate(obj)})
                mem=rv32.Memory(data)
                out,pc,stop=rv32.execute(self.image,regs,mem)
                expected_regs=regs[:]; expected_regs[12:16]=changed
                self.assertEqual(out,expected_regs)
                self.assertEqual((pc,stop),(0x12a08,'tail') if kind=='tail' else (0x76543210,'ret'))
                if copied is not None: obj[4:7]=copied
                if numeric is not None: obj[7]=numeric
                if kind=='tail': obj[8]=0xaf
                expected_data=dict(data); expected_data.update({0x2000+i:value for i,value in enumerate(obj)})
                self.assertEqual(mem.bytes,expected_data)

    def test_register_only_valid_instruction_mutation(self):
        # c.li a3,0 -> c.li a2,0. The copy-only path later overwrites
        # a3 with 1, so memory and events match but the a2 sentinel does not.
        data={0x1000:0,0x1001:6,0x1002:0x34,0x1003:0x12,
              0x1004:0x5a,0x2002:0}
        regs=self.regs(); regs[12]=0x12345678; regs[13]=0x87654321
        original=rv32.Memory(data)
        good,pc,stop=rv32.execute(self.image,regs,original)
        bad=bytearray(self.image); offset=0xc6b6-rv32.BASE
        self.assertEqual(bytes(bad[offset:offset+2]),bytes.fromhex('8146'))
        bad[offset:offset+2]=bytes.fromhex('0146')
        with self.assertRaisesRegex(ValueError,'hash'):
            rv32.execute(bytes(bad),regs,rv32.Memory(data))
        old=rv32.SHA256
        try:
            rv32.SHA256=hashlib.sha256(bad).hexdigest()
            altered=rv32.Memory(data)
            out,mutant_pc,mutant_stop=rv32.execute(bytes(bad),regs,altered)
        finally:
            rv32.SHA256=old
        self.assertEqual((mutant_pc,mutant_stop),(pc,stop))
        self.assertEqual(altered.events,original.events)
        self.assertEqual(altered.bytes,original.bytes)
        self.assertEqual(good[12],0x12345678)
        self.assertEqual(out[12],0)
        self.assertEqual(out[:12]+out[13:],good[:12]+good[13:])

    def test_valid_gate_mutation_changes_trace(self):
        data = {0x1000:0,0x1001:6,0x1002:0x34,0x1003:0x12,0x1004:0x5a,0x2002:1}
        normal = rv32.Memory(data)
        _,pc,reason = rv32.execute(self.image,self.regs(),normal)
        self.assertEqual((pc,reason),(0x12a08,'tail'))
        bad=bytearray(self.image); offset=0xc6b0-rv32.BASE
        self.assertEqual(bytes(bad[offset:offset+2]),bytes.fromhex('858b'))
        bad[offset:offset+2]=bytes.fromhex('818b')  # c.andi a5,0 instead of 1
        with self.assertRaisesRegex(ValueError,'hash'):
            rv32.execute(bytes(bad),self.regs(),rv32.Memory(data))
        old=rv32.SHA256
        try:
            rv32.SHA256=hashlib.sha256(bad).hexdigest()
            changed=rv32.Memory(data)
            _,pc,reason=rv32.execute(bytes(bad),self.regs(),changed)
            self.assertEqual((pc,reason),(0x12345678,'ret'))
            self.assertEqual(changed.events,[('read',0x1000,4,0x12340600)])
        finally: rv32.SHA256=old

    def test_unsupported_original_slice_mutation(self):
        # Override only the in-process test hash for a controlled invalid opcode.
        # Public calls retain the exact original BIN identity check.
        bad=bytearray(self.image); bad[rv32.START-rv32.BASE:rv32.START-rv32.BASE+4]=b'\xff\xff\xff\xff'
        old=rv32.SHA256
        try:
            rv32.SHA256=hashlib.sha256(bad).hexdigest()
            with self.assertRaisesRegex(ValueError,'unsupported instruction length'): rv32.execute(bytes(bad),self.regs(),rv32.Memory())
        finally: rv32.SHA256=old


if __name__ == '__main__': unittest.main()
