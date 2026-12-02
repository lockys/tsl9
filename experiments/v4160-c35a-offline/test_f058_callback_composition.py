import unittest
import probe
import f058_callback_composition as m

M = 0xffffffff
BF = 0x2000bf12
DEST = 0x2000bf8c


def oracle(initial, memory, sp, interrupt=False, deny_read=(), deny_write=()):
    r = initial.copy(); r[0] = 0; mem = memory.copy(); ev = []; tr = []
    def step(pc): tr.append(pc)
    def access(pc, kind, addr, n, value=0):
        addr &= M; addresses = [(addr+i)&M for i in range(n)]
        ev.append((kind,pc,addr,n,value & ((1 << (8*n))-1)) if kind == 'write' else (kind,pc,addr,n))
        if any(a not in mem or a in (deny_read if kind == 'read' else deny_write) for a in addresses):
            raise m.Fault(kind,pc,r,mem,ev,tr)
        if kind == 'read': return sum(mem[a] << (8*i) for i,a in enumerate(addresses))
        for i,a in enumerate(addresses): mem[a] = (value >> (8*i)) & 255
    step(0xbd6e); r[2]=(r[2]-16)&M
    step(0xbd70); access(0xbd70,'write',r[2]+12,4,r[1])
    step(0xbd72); r[15]=0x2000bd72
    step(0xbd76); access(0xbd76,'write',BF,1,r[10])
    step(0xbd7a); r[1]=0xbd7e
    step(0xf058)
    step(0xf08c); r[2]=(r[2]-16)&M
    step(0xf08e); r[10]=0xf08e
    step(0xf092); r[10]=0xedf2
    step(0xf096); access(0xf096,'write',r[2]+12,4,r[1])
    step(0xf098); r[1]=0xf09c
    # The specified synthetic hook verifies link, then changes registers and RAM.
    if r[1] != 0xf09c: raise ValueError('bad link')
    r[2]=sp; r[8]=0x87654321; r[10]=0xaabbccdd
    access(0x90b0,'write',BF,1,0xa5)
    if interrupt: return ('interrupt',0x90b0,tuple(r),mem,tuple(ev),tuple(tr))
    step(0xf09c); r[1]=access(0xf09c,'read',r[2]+12,4)
    step(0xf09e); r[15]=1
    step(0xf0a0); r[14]=0x2000c0a0
    step(0xf0a4); access(0xf0a4,'write',DEST,1,1)
    step(0xf0a8); r[10]=0
    step(0xf0aa); r[2]=(r[2]+16)&M
    return ('return',0xf0ac,tuple(r),mem,tuple(ev),tuple(tr))


def hook(sp, interrupt=False):
    def run(s):
        if s.regs[1] != 0xf09c: raise ValueError('bad link')
        s.regs[2]=sp; s.regs[8]=0x87654321; s.regs[10]=0xaabbccdd
        s.access('write',BF,1,0xa5)
        return 'interrupt' if interrupt else 'return'
    return run


def fault_state(e): return str(e),e.pc,e.regs,e.mem,e.events,e.trace


class Composition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=(probe.ROOT/probe.BIN).read_bytes(); cls.code=m.code_from_bin(cls.raw)

    def case(self, sp):
        r=[(0x91335577+i*0x1020304)&M for i in range(32)]
        r[2]=0x80001000; r[10]=0
        mem={a:0x71 for a in range(r[2]-32,r[2])}
        mem.update({BF:0x99,DEST:0x42,DEST+1:0x78})
        for i in range(4): mem[(sp+12+i)&M]=0x10+i
        return r,mem

    def check(self, sp, interrupt=False, **kw):
        r,mem=self.case(sp)
        try: expected=oracle(r,mem,sp,interrupt,**kw)
        except m.Fault as e:
            with self.assertRaises(m.Fault) as got: m.execute(self.code,r,mem,hook(sp,interrupt),**kw)
            self.assertEqual(fault_state(got.exception),fault_state(e))
        else:
            self.assertEqual(m.execute(self.code,r,mem,hook(sp,interrupt),**kw),expected)

    def test_composition_and_aliases(self):
        for sp in (0,1,0xffffffff,0xfffffff0,0x80000fe0, BF-12, *(DEST-12-i for i in range(4))):
            with self.subTest(sp=sp):
                self.check(sp); self.check(sp,True)
                for i in range(4): self.check(sp,deny_read=(((sp+12+i)&M),))
                self.check(sp,deny_write=(DEST,))

    def test_hook_fault_and_prior_fault(self):
        sp=0x80000fe0
        self.check(sp,deny_write=(0x80000ffc,))
        self.check(sp,deny_write=(0x80000fec,))
        r,mem=self.case(sp); mem[0x5000]=0x42
        # Independent oracle supplies the expected prefix and first hook write.
        _,_,regs,ram,events,trace=oracle(r,mem,sp,True)
        regs=list(regs); regs[9]=0x13579bdf
        for manual in (False, True):
            def fail(s):
                hook(sp)(s)
                s.regs[9]=0x13579bdf
                if manual:
                    # Deliberately stale, conflicting snapshots must be ignored.
                    raise m.Fault('manual',0x1234,[0]*32,{},(('fake',),),(0x9999,))
                s.access('write',0x5000,1,0x77)
            with self.subTest(manual=manual):
                with self.assertRaises(m.Fault) as f:
                    m.execute(self.code,r,mem,fail,deny_write=(0x5000,))
                extra=() if manual else (('write',0x90b0,0x5000,1,0x77),)
                expected=('manual' if manual else 'write',0x1234 if manual else 0x90b0,
                          tuple(regs),ram,events+extra,trace)
                self.assertEqual(fault_state(f.exception),expected)

    def test_hook_reads_prefix_write(self):
        sp=0x80000fe0; r,mem=self.case(sp)
        _,_,regs,ram,events,trace=oracle(r,mem,sp,True)
        # Replace the oracle hook write with a read of the prefix's zero byte.
        ram[BF]=0; regs=list(regs); regs[8]=0; regs[10]=0xedf2
        expected=('interrupt',0x90b0,tuple(regs),ram,
                  events[:-1]+(('read',0x90b0,BF,1),),trace)
        def read_prefix(s):
            s.regs[2]=sp
            s.regs[8]=s.access('read',BF,1)
            return 'interrupt'
        self.assertEqual(m.execute(self.code,r,mem,read_prefix),expected)

    def test_identity_jal_and_mutants(self):
        self.assertEqual(m.jal(self.code[0xf098],0xf098),(1,0x90b0))
        b=bytearray(self.raw); b[0]^=1
        with self.assertRaises(ValueError): m.code_from_bin(b)
        r,mem=self.case(0x80000fe0)
        with self.assertRaises(ValueError): m.execute(self.code,r,mem,hook(0x80000fe0),_mutant='link')
        self.assertNotEqual(m.execute(self.code,r,mem,hook(0x80000fe0),_mutant='address'),oracle(r,mem,0x80000fe0))
        self.assertNotEqual(m.execute(self.code,r,mem,hook(0x80000fe0,True),_mutant='continue'),oracle(r,mem,0x80000fe0,True))
        for pc in (0xf098,0xf09c,0xf0ac):
            bad=self.code.copy(); b=bytearray(bad[pc]); b[0]^=1; bad[pc]=bytes(b)
            with self.assertRaises(m.Fault): m.execute(bad,r,mem,hook(0x80000fe0))

    def test_nonzero_other_edge(self):
        r,mem=self.case(0); r[10]=1
        gp=r[3]+84; ptr=0x4000
        for i in range(4): mem[gp+i]=(ptr>>(8*i))&255
        mem[ptr+3]=0
        def forbidden(s): self.fail('hook must not execute')
        self.assertEqual(m.execute(self.code,r,mem,forbidden)[0:2],('other-edge',0xf088))

if __name__=='__main__': unittest.main()
