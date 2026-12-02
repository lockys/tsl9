import unittest
import probe
import f058_90b0_scan as scan
import test_f058_90b0_scan as fixtures
import scan_match_prefix as m


def put(mem, addr, value):
    for i in range(4): mem[(addr+i)&m.MASK] = (value >> (8*i)) & 255


def expected(regs, mem, deny=()):
    r=list(regs); r[0]=0; ram=dict(mem); ev=[]; trace=[]
    def load(pc, addr):
        addr &= m.MASK; ev.append(('read',pc,addr,4))
        aa=[(addr+i)&m.MASK for i in range(4)]
        if any(a not in ram or a in deny for a in aa):
            raise m.Fault('read',pc,r,ram,ev,trace)
        return int.from_bytes(bytes(ram[a] for a in aa),'little')
    trace.append(0x90cc); r[15]=12
    trace.append(0x90ce); r[15]=(12*r[8])&m.MASK
    trace.append(0x90d2); r[15]=(r[15]+r[9])&m.MASK
    trace.append(0x90d4); r[10]=load(0x90d4,r[15]+8)
    trace.append(0x90d6)
    if r[10]==0: return 0x90e0,tuple(r),ram,tuple(ev),tuple(trace)
    trace.append(0x90d8); r[15]=0x40000
    trace.append(0x90dc); r[15]=load(0x90dc,0x40068)
    return 0x90de,tuple(r),ram,tuple(ev),tuple(trace)


class Match(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=(probe.ROOT/probe.BIN).read_bytes()
        cls.code=m.code_from_bin(cls.raw)
        cls.scan_code=scan.code_from_bin(cls.raw)

    def test_scan_a3_instruction_evidence(self):
        # 90c6 is c.lw a3,4(a5), followed by bne a3,a0,9110;
        # the taken path increments only s0/a5 and loops back to 90c6.
        self.assertEqual(self.raw[0x90c6-0x8000:0x90cc-0x8000],
                         bytes.fromhex('d4436394a604'))
        self.assertEqual(self.raw[0x9110-0x8000:0x9118-0x8000],
                         bytes.fromhex('0504b107e319e4fa'))
        scan.entry.verify(self.raw)
        scan.scan.verify(self.raw)

    def test_all_slots_integrated(self):
        fixture=fixtures.Integration()
        for slot in range(15):
            for payload in (0,0x89abcdef):
                with self.subTest(slot=slot,payload=payload):
                    r,ram=fixture.setup_case(slot)
                    put(ram,fixtures.T+12*slot+8,payload); put(ram,0x40068,0x12345679)
                    boundary=scan.execute(self.scan_code,r,ram)
                    full=[(i*0x1234567)&m.MASK for i in range(32)]
                    regs,shared=m.handoff(boundary,full)
                    before=shared.copy()
                    result=m.execute(self.code,regs,shared)
                    self.assertEqual(result,expected(regs,shared))
                    self.assertEqual(result[0],0x90de if payload else 0x90e0)
                    self.assertEqual(result[1][10],payload)
                    self.assertEqual(shared,before)
                    self.assertEqual(regs[5],full[5])
                    self.assertEqual(regs[13],fixtures.KEY)
                    self.assertEqual(regs[13],regs[10])
                    self.assertEqual(result[1][13],fixtures.KEY)

    def test_scan_stack_alias_across_handoff(self):
        fixture=fixtures.Integration()
        for target in (fixtures.T+8, 0x40068):
            with self.subTest(target=target):
                r,ram=fixture.setup_case(0,sp=target+40)
                r[8]=0x76543210
                if target == fixtures.T+8:
                    # The neighbouring s1 save also aliases slot 0's key.
                    r[9]=fixtures.KEY
                put(ram,fixtures.T+8,0x12345678)
                put(ram,0x40068,0x11111111)
                # The entry's s0 save at original sp-40 replaces the target.
                before=ram.copy()
                boundary=scan.execute(self.scan_code,r,ram)
                self.assertEqual(boundary,fixtures.oracle(r,ram))
                self.assertEqual(ram,before)
                self.assertEqual(scan.entry.read(boundary[2],target),0x76543210)
                full=[0xabcdef01]*32
                regs,shared=m.handoff(boundary,full)
                result=m.execute(self.code,regs,shared)
                self.assertEqual(result,expected(regs,shared))
                self.assertEqual(result[0],0x90de)
                self.assertEqual(result[1][10],0x76543210 if target==fixtures.T+8 else 0x12345678)
                self.assertEqual(result[1][15],0x76543210 if target==0x40068 else 0x11111111)
                self.assertEqual(result[3],(('read',0x90d4,fixtures.T+8,4),('read',0x90dc,0x40068,4)))

    def test_wrap_alias_faults(self):
        for s0,s1 in ((0xffffffff,4),(0x40000000,0xfffffff8),(1,0x40054)):
            r=list(range(32)); r[8]=s0; r[9]=s1
            addr=(12*s0+s1+8)&m.MASK
            for payload in (0,0x76543210):
                ram={}; put(ram,addr,payload); put(ram,0x40068,0x11223344)
                self.assertEqual(m.execute(self.code,r,ram),expected(r,ram))
                for target in (addr,0x40068):
                    if target==0x40068 and int.from_bytes(bytes(ram[(addr+i)&m.MASK] for i in range(4)),'little')==0: continue
                    for byte in range(4):
                        bad=(target+byte)&m.MASK
                        for missing in (False,True):
                            memory=ram.copy()
                            if missing: memory.pop(bad,None)
                            deny=() if missing else (bad,)
                            with self.assertRaises(m.Fault) as a: m.execute(self.code,r,memory,deny)
                            with self.assertRaises(m.Fault) as b: expected(r,memory,deny)
                            self.assertEqual((a.exception.pc,a.exception.regs,a.exception.mem,a.exception.events,a.exception.trace),
                                             (b.exception.pc,b.exception.regs,b.exception.mem,b.exception.events,b.exception.trace))

    def test_identity_and_mutations(self):
        raw=bytearray(self.raw); raw[0]^=1
        with self.assertRaises(ValueError): m.code_from_bin(raw)
        r=[0]*32; r[8]=1; r[9]=0x1000
        ram={}; put(ram,0x1014,7); put(ram,0x1010,0); put(ram,0x40068,42)
        baseline=expected(r,ram)
        for pc in m.CODE:
            bad=dict(self.code); bad[pc]=bytes([bad[pc][0]^1])+bad[pc][1:]
            with self.assertRaises(m.Fault): m.execute(bad,r,ram)
        # Distinct, predetermined outcomes: stride reads mapped 0x1010;
        # offset reads absent 0x1010 only after removing it; inverted branch
        # exits with nonzero payload. Never accept an arbitrary fault.
        stride=m.execute(self.code,r,ram,_mutant='stride')
        self.assertEqual((stride[0],stride[1][10],stride[3]),
                         (0x90e0,0,(('read',0x90d4,0x1010,4),)))
        missing=ram.copy()
        for i in range(4): del missing[0x1010+i]
        with self.assertRaises(m.Fault) as fault:
            m.execute(self.code,r,missing,_mutant='offset')
        self.assertEqual(str(fault.exception),'read')
        self.assertEqual(fault.exception.pc,0x90d4)
        self.assertEqual(fault.exception.events,(('read',0x90d4,0x1010,4),))
        branch=m.execute(self.code,r,ram,_mutant='branch')
        self.assertEqual((branch[0],branch[1][10],branch[3]),
                         (0x90e0,7,(('read',0x90d4,0x1014,4),)))
        self.assertNotEqual(stride,baseline)
        self.assertNotEqual(branch,baseline)
        with self.assertRaises(ValueError): m.handoff(('other-edge',0),r)

if __name__=='__main__': unittest.main()
