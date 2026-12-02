import random
import unittest
import after_8202 as s
import slice as previous

M = 0xffffffff
A = 0x2000bee8


def oracle(memory, registers):
    r = registers.copy(); m = memory.copy(); t = []
    result = r[10]; x = r[8]; y = r[9]
    pcs = [0xab96]
    if result:
        pcs.extend((0xab98, 0xab9c)); r[10] = 150
        if x >= y:
            pcs.append(0xaba0)
        if x != y:
            if x > y:
                pcs.append(0xaba4); r[10] = 151
            pcs.append(0xaba8)
            return dict(registers=r, memory=m, trace=t, pcs=pcs, pc=0xaba8, boundary='call', target=0x167a6)
    pcs.extend((0xabac, 0xabb0, 0xabb4, 0xabb6, 0xabb8, 0xabba, 0xabbc, 0xabbe))
    r[15] = 0x2000bbac; m[A] = x & 255; t.append(('write', A, 1, x & 255)); r[10] = 1
    for reg, off in ((1, 12), (8, 8), (9, 4)):
        addr = (r[2] + off) & M
        v = int.from_bytes(bytes(m[(addr+i)&M] for i in range(4)), 'little')
        r[reg] = v; t.append(('read', addr, 4, v))
    r[2] = (r[2]+16)&M
    return dict(registers=r, memory=m, trace=t, pcs=pcs, pc=0xabbe, boundary='indirect', target=r[1]&~1)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = s.BIN.read_bytes(); cls.code = s.decode(cls.data)

    def test_mutations(self):
        for pc, raw in s.INS.items():
            off = pc - 0x8000
            for i in range(len(bytes.fromhex(raw))):
                for bit in range(8):
                    data = bytearray(self.data); data[off+i] ^= 1 << bit
                    with self.assertRaises(ValueError): s.decode(data, False)
            with self.assertRaises(ValueError): s.decode(self.data[:off+len(bytes.fromhex(raw))-1], False)
        data = bytearray(self.data); data[0] ^= 1
        with self.assertRaises(ValueError): s.decode(data)
        with self.assertRaises(ValueError): s.decode(self.data[:-1])
        with self.assertRaises(ValueError): s.run({}, {}, [0]*32)

    def test_oracle_control_alias_wrap(self):
        rng = random.Random(4160)
        for sp in [0, 0xfffffff4, 0xffffffff, 0x1000] + [(A-i)&M for i in range(4,16)]:
            for ret in (0, 1, 0xffffffff):
                for x,y in ((0,0),(0,1),(1,0),(0xffffffff,0),(0,0xffffffff),(0x80000000,0x7fffffff),(42,42)):
                    r = [rng.getrandbits(32) for _ in range(32)]; r[0]=0; r[2]=sp; r[8]=x; r[9]=y; r[10]=ret
                    mem = {(sp+i)&M:rng.randrange(256) for i in range(4,16)}; mem[A]=93
                    before = mem.copy(); old = r.copy()
                    got = s.run(self.code,mem,r)
                    self.assertEqual(got,oracle(mem,r)); self.assertEqual(mem,before); self.assertEqual(r,old)
                    if ret and x != y:
                        self.assertEqual((got['pc'],got['target'],got['registers'][10]),(0xaba8,0x167a6,150 if x<y else 151))
                    else:
                        self.assertEqual((got['pc'],got['boundary'],got['registers'][10]),(0xabbe,'indirect',1))

    def test_injected_effects_from_prior_boundary(self):
        regs=[0]*32; regs[2]=0x1000; regs[10]=9; regs[1]=0xb001
        pre=previous.run(previous.decode(self.data), {A:8}, regs)
        self.assertEqual((pre['pc'],pre['target']),(0xab92,0x8202))
        # Model the JAL link then arbitrary callee changes, including saved ra.
        r=pre['registers'].copy(); m=pre['memory'].copy(); r[1]=0xab96
        r[10]=0; r[8]=0xfe; r[2]=0xfffffff8
        for i,b in enumerate((1,2,3,4,5,6,7,8,9,10,11,12)):
            m[(r[2]+4+i)&M]=b
        out=s.run(self.code,m,r)
        self.assertEqual(out,oracle(m,r)); self.assertEqual(out['target'],0x0c0b0a08)
        self.assertEqual(out['memory'][A],0xfe)

    def test_missing_invalid(self):
        r=[0]*32
        with self.assertRaises(KeyError): s.run(self.code,{},r)
        mem={i:0 for i in range(4,16)}; mem[12]=256
        with self.assertRaises(ValueError): s.run(self.code,mem,r)
        r[0]=1
        with self.assertRaises(ValueError): s.run(self.code,mem,r)

if __name__ == '__main__': unittest.main()
