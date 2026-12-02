import unittest
import probe as p
import writer_f058_projection as prior
import f058_zero_return as m

DEST=0x2000bf8c

# Straight-line specification, separate from the PC dispatcher.
def expected(initial, memory, deny_read=(), deny_write=(), stop_before=None):
    r=initial.copy(); r[0]=0; mem=memory.copy(); trace=[]; events=[]
    def checkpoint(pc):
        if pc==stop_before: raise m.Fault('instruction',pc,r,mem,events,trace)
        trace.append(pc)
    checkpoint(0xf09c)
    addr=(r[2]+12)&0xffffffff
    events.append(('read',0xf09c,addr,4))
    addresses=[(addr+i)&0xffffffff for i in range(4)]
    if any(a not in mem or a in deny_read for a in addresses):
        raise m.Fault('read',0xf09c,r,mem,events,trace)
    r[1]=int.from_bytes(bytes(mem[a] for a in addresses),'little')
    checkpoint(0xf09e); r[15]=1
    checkpoint(0xf0a0); r[14]=0x2000c0a0
    checkpoint(0xf0a4)
    events.append(('write',0xf0a4,DEST,1,1))
    if DEST not in mem or DEST in deny_write:
        raise m.Fault('write',0xf0a4,r,mem,events,trace)
    mem[DEST]=1
    checkpoint(0xf0a8); r[10]=0
    checkpoint(0xf0aa); r[2]=(r[2]+16)&0xffffffff
    if stop_before==0xf0ac: raise m.Fault('instruction',0xf0ac,r,mem,events,trace)
    return 0xf0ac,tuple(r),mem,tuple(events),tuple(trace)

def state(exc):
    return str(exc),exc.pc,exc.regs,exc.mem,exc.events,exc.trace

class ReturnTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=(p.ROOT/p.BIN).read_bytes()
        cls.code=m.code_from_bin(cls.raw)
        for pc,h in m.CODE.items():
            if cls.code[pc]!=bytes.fromhex(h): raise RuntimeError('instruction mismatch')

    def case(self, sp, seed=0x98765432):
        r=[(0x1020304*i+seed)&m.MASK for i in range(32)]; r[2]=sp
        mem={((sp+12+i)&m.MASK): v for i,v in enumerate((0x12,0x34,0x56,0x78))}
        mem.setdefault(DEST,0x99)
        return r,mem

    def check(self,r,mem,**kw):
        try: result=expected(r,mem,**kw)
        except m.Fault as e:
            with self.assertRaises(m.Fault) as a: m.execute(self.code,r,mem,**kw)
            self.assertEqual(state(a.exception),state(e))
        else: self.assertEqual(m.execute(self.code,r,mem,**kw),result)

    def test_states_and_aliases(self):
        for sp in (0,1,0xfffffff0,0xffffffff,0x80001000,*(DEST-12-i for i in range(4))):
            r,mem=self.case(sp)
            self.check(r,mem)
            for i in range(4):
                addr=(sp+12+i)&m.MASK
                self.check(r,mem,deny_read=(addr,))
                missing=mem.copy(); del missing[addr]; self.check(r,missing)
            self.check(r,mem,deny_write=(DEST,))
            missing=mem.copy(); del missing[DEST]; self.check(r,missing)

    def test_resume_from_prior_boundary(self):
        r,mem=self.case(0x80001000)
        # Prior zero path needs its own stack slots and writer byte.
        r[10]=0; r[1]=0x12345678
        for a in range(r[2]-32,r[2]): mem[a]=0x71
        mem[0x2000bf12]=0
        code={pc:self.raw[pc-0x8000:pc-0x8000+len(bytes.fromhex(h))] for pc,h in prior.CODE.items()}
        pc,regs,ram,_,_=prior.execute(code,r,mem)
        self.assertEqual(pc,0xf098)
        # Hypothetical callee can change every register and RAM, including live sp.
        injected=list(regs); injected[2]=0xffffffff; injected[10]=0xabcdef01
        for i in range(4): ram[(injected[2]+12+i)&m.MASK]=0x10+i
        self.check(injected,ram)

    def test_instruction_mutations_and_identity(self):
        for seed in (0,0x98765432,0xffffffff,0x55aa55aa):
            for sp in (0x80001000,0xffffffff,DEST-12):
                r,mem=self.case(sp,seed)
                for pc,b in self.code.items():
                    for i in range(len(b)):
                        bad=self.code.copy(); changed=bytearray(b); changed[i]^=1; bad[pc]=bytes(changed)
                        with self.subTest(seed=seed,sp=sp,pc=hex(pc),byte=i):
                            with self.assertRaises(m.Fault) as e: expected(r,mem,stop_before=pc)
                            with self.assertRaises(m.Fault) as f: m.execute(bad,r,mem)
                            self.assertEqual(state(f.exception),state(e.exception))
        raw=bytearray(self.raw); raw[0]^=1
        with self.assertRaises(ValueError): m.code_from_bin(raw)

    def test_preservation_backgrounds(self):
        for seed in (0,1,0x98765432,0xffffffff,0x55aa55aa):
            for sp in (0x80001000,0xffffffff,DEST-12):
                r,mem=self.case(sp,seed)
                self.check(r,mem)

    def test_semantic_mutants(self):
        # Original bytes pass the same gate; only semantics are perturbed.
        for mutant,sp in (('clobber',0x80001000),('address',0x80001000),('wrap',0xffffffff)):
            r,mem=self.case(sp)
            mem[DEST+1]=0x77
            with self.subTest(mutant=mutant):
                self.assertNotEqual(m.execute(self.code,r,mem,_mutant=mutant),expected(r,mem))
        r,mem=self.case(0x80001000)
        with self.assertRaises(m.Fault) as e: expected(r,mem,deny_write=(DEST,))
        with self.assertRaises(m.Fault) as a: m.execute(self.code,r,mem,deny_write=(DEST,),_mutant='fault_order')
        self.assertNotEqual(state(a.exception),state(e.exception))
        self.assertNotEqual(a.exception.events,e.exception.events)

    def test_tail_target(self):
        w=int.from_bytes(self.code[0xf0ac],'little')
        imm=((w>>31)&1)<<20 | ((w>>12)&255)<<12 | ((w>>20)&1)<<11 | ((w>>21)&1023)<<1
        if imm & (1<<20): imm-=1<<21
        self.assertEqual((w&127,(w>>7)&31,0xf0ac+imm),(0x6f,0,0xedf2))

if __name__=='__main__': unittest.main()
