import unittest
from unittest import mock
import probe
import scan_match_prefix as prefix
import scan_match_zero_tail as m
import f058_90b0_scan as scan
import test_f058_90b0_scan as fixtures


def put(mem, addr, value, width=4):
    for i in range(width): mem[(addr+i)&m.MASK] = (value >> (8*i))&255


def oracle(regs, memory, dr=(), dw=()):
    r=list(regs); r[0]=0; mem=dict(memory); ev=[]; trace=[]
    def step(pc): trace.append(pc)
    def access(pc, addr, n, write=False):
        addr &= m.MASK; ev.append(('write' if write else 'read',pc,addr,n))
        aa=[(addr+i)&m.MASK for i in range(n)]
        if any(a not in mem or a in (dw if write else dr) for a in aa):
            raise m.Fault('write' if write else 'read',pc,r,mem,ev,trace)
        if write:
            for a in aa: mem[a]=0
        else: return int.from_bytes(bytes(mem[a] for a in aa),'little')
    step(0x90e0); r[15]=12
    step(0x90e2); r[15]=(r[8]*12)&m.MASK
    step(0x90e6); r[11]=1
    step(0x90e8); r[11]=(1 << (r[8]&31))&m.MASK
    step(0x90ec); r[8]=access(0x90ec,r[2]+8,4)
    step(0x90ee); r[1]=access(0x90ee,r[2]+12,4)
    step(0x90f0); r[11]=(r[11]<<16)&m.MASK
    step(0x90f2); r[10]=access(0x90f2,r[3]+166,1)
    step(0x90f6); r[11] >>= 16
    step(0x90f8); r[9]=(r[9]+r[15])&m.MASK
    step(0x90fa); r[15]=0x40000
    step(0x90fe); access(0x90fe,r[9]+4,4,True)
    step(0x9102); access(0x9102,r[9]+8,4,True)
    step(0x9106); r[6]=access(0x9106,0x4005c,4)
    step(0x910a); r[9]=access(0x910a,r[2]+4,4)
    step(0x910c); r[2]=(r[2]+16)&m.MASK
    return 0x910e,tuple(r),mem,tuple(ev),tuple(trace)


def snapshot(e): return str(e),e.pc,e.regs,e.mem,e.events,e.trace


def boundaries(initial, memory):
    """Independent fixture-to-boundary calculation, including prior aliasing."""
    r=list(initial); r[0]=0; mem=dict(memory); sp=r[2]
    put(mem,sp-4,r[1]); put(mem,0x2000bf12,r[10],1)
    put(mem,sp-20,0xbd7e)
    put(mem,sp-40,r[8]); put(mem,sp-44,r[9]); put(mem,sp-36,0xf09c)
    r[1]=0xf09c; r[2]=(sp-48)&m.MASK; r[10]=fixtures.KEY
    r[9]=fixtures.T; r[14]=15
    for index in range(15):
        address=fixtures.T+12*index+4
        key=int.from_bytes(bytes(mem[(address+i)&m.MASK] for i in range(4)),'little')
        if key==fixtures.KEY: break
    else: raise ValueError('fixture has no match')
    r[8]=index; r[13]=key; r[15]=(fixtures.T+12*index)&m.MASK
    scan_state=(tuple(r),dict(mem))
    address=(r[15]+8)&m.MASK
    r[10]=int.from_bytes(bytes(mem[(address+i)&m.MASK] for i in range(4)),'little')
    if r[10]!=0: raise ValueError('fixture payload not zero')
    return scan_state,(tuple(r),dict(mem))


class Tail(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=(probe.ROOT/probe.BIN).read_bytes(); cls.code=m.code_from_bin(cls.raw)
        cls.sc=scan.code_from_bin(cls.raw); cls.pre=prefix.code_from_bin(cls.raw)

    def setup_case(self, slot=0, sp=None):
        fixture=fixtures.Integration()
        args={} if sp is None else {'sp':sp}
        r,ram=fixture.setup_case(slot,**args)
        for i in (4,5,6,7,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31):
            r[i]=(0x1020304*i)&m.MASK
        put(ram,fixtures.T+12*slot+8,0)
        r[3]=0x3000; put(ram,0x30a6,0xe7,1); put(ram,0x4005c,0x13579bdf)
        expected_scan,expected_prefix=boundaries(r,ram)
        b=scan.execute(self.sc,r,ram)
        regs,mem=prefix.handoff(b,r)
        self.assertEqual((regs,mem),expected_scan)
        p=prefix.execute(self.pre,regs,mem)
        self.assertEqual(p[0],0x90e0)
        self.assertEqual((p[1],p[2]),expected_prefix)
        result=m.handoff(p)
        self.assertEqual(result,expected_prefix)
        return result

    def test_all_slots_and_live_state(self):
        for slot in range(15):
            with self.subTest(slot=slot):
                r,mem=self.setup_case(slot); before=mem.copy()
                got=m.execute(self.code,r,mem)
                self.assertEqual(got,oracle(r,mem)); self.assertEqual(mem,before)
                self.assertEqual(got[1][11],1<<slot)
                self.assertEqual(got[1][10],0xe7)
                self.assertEqual(got[1][6],0x13579bdf)
                self.assertEqual(got[2][fixtures.T+12*slot+4],0)

    def test_alias_and_shift_width(self):
        # Slot writes can overwrite the saved s1 before its later reload.
        for delta in (0,4,8,12):
            base,mem=self.setup_case(0); r=list(base); r[2]=fixtures.T+delta
            for off in (4,8,12):
                for i in range(4): mem.setdefault(r[2]+off+i,0x78)
            self.assertEqual(m.execute(self.code,r,mem),oracle(r,mem))
        for n in (15,16,31,32,33,0xffffffff):
            r=[0]*32; r[2]=0x1000; r[3]=0x2000; r[8]=n; r[9]=(0x5000-12*n)&m.MASK
            mem={}
            for a in (0x1004,0x1008,0x100c,0x5004,0x5008,0x4005c): put(mem,a,0x12345678)
            put(mem,0x20a6,0xf1,1)
            got=m.execute(self.code,r,mem); self.assertEqual(got,oracle(r,mem))
            self.assertEqual(got[1][11],((1 << (n&31))&0xffff))

    def test_fault_order_and_byte_boundaries(self):
        r,mem=self.setup_case(3)
        baseline=oracle(r,mem)
        for kind,pc,addr,width in baseline[3]:
            for i in range(width):
                for missing in (False,True):
                    bad=(addr+i)&m.MASK; ram=mem.copy()
                    # Earlier writes can make the same byte inaccessible first.
                    if missing: ram.pop(bad,None)
                    dr=(bad,) if not missing and kind=='read' else ()
                    dw=(bad,) if not missing and kind=='write' else ()
                    with self.assertRaises(m.Fault) as a: m.execute(self.code,r,ram,dr,dw)
                    with self.assertRaises(m.Fault) as b: oracle(r,ram,dr,dw)
                    self.assertEqual(snapshot(a.exception),snapshot(b.exception))
        # Both writes denied: first one wins, and is atomic.
        with self.assertRaises(m.Fault) as ex:
            m.execute(self.code,r,mem,deny_write=(fixtures.T+40,fixtures.T+44))
        self.assertEqual(ex.exception.pc,0x90fe)
        self.assertEqual(ex.exception.mem,mem)

    def test_handoff_mutants_detected_by_boundary_checks(self):
        fixture=fixtures.Integration(); r,ram=fixture.setup_case(2)
        put(ram,fixtures.T+32,0); r[3]=0x3000
        expected_scan,expected_prefix=boundaries(r,ram)
        b=scan.execute(self.sc,r,ram); regs,mem=prefix.handoff(b,r)
        self.assertEqual((regs,mem),expected_scan)
        p=prefix.execute(self.pre,regs,mem); self.assertEqual((p[1],p[2]),expected_prefix)
        for phase in ('scan','prefix'):
            expected=expected_scan if phase=='scan' else expected_prefix
            module=prefix if phase=='scan' else m
            original=module.handoff
            for kind in ('register','ram'):
                def broken(*args):
                    rr,mm=original(*args); rr=list(rr); mm=dict(mm)
                    if kind=='register': rr[17]^=1
                    else: mm[fixtures.T+28]^=1
                    return tuple(rr),mm
                with mock.patch.object(module,'handoff',side_effect=broken):
                    actual=module.handoff(b,r) if phase=='scan' else module.handoff(p)
                    with self.assertRaises(AssertionError): self.assertEqual(actual,expected)

    def test_store_order_mutants_and_full_fault_snapshots(self):
        for alias in (False,True):
            r,mem=self.setup_case(0); r=list(r)
            if alias:
                # First store overwrites saved s1; reload at 910a must see zero.
                r[2]=fixtures.T
                put(mem,r[2]+4,0x11223344); put(mem,r[2]+8,0x55667788)
                put(mem,r[2]+12,0x99aabbcc)
            first=fixtures.T+4; second=fixtures.T+8
            good=m.execute(self.code,r,mem); self.assertEqual(good,oracle(r,mem))
            if alias: self.assertEqual(good[1][9],0)
            swapped=m.execute(self.code,r,mem,_mutant='swap-stores')
            self.assertNotEqual(swapped,good)
            self.assertEqual(swapped[3][3:5],(('write',0x90fe,second,4),('write',0x9102,first,4)))
            for denied,pc in (((first,second),0x90fe),((second,),0x9102)):
                with self.assertRaises(m.Fault) as expected: oracle(r,mem,dw=denied)
                with self.assertRaises(m.Fault) as actual: m.execute(self.code,r,mem,deny_write=denied)
                self.assertEqual(snapshot(actual.exception),snapshot(expected.exception))
                self.assertEqual(actual.exception.pc,pc)
                for mutant in ('swap-stores','late-event'):
                    with self.assertRaises(m.Fault) as changed:
                        m.execute(self.code,r,mem,deny_write=denied,_mutant=mutant)
                    self.assertNotEqual(snapshot(changed.exception),snapshot(expected.exception))
                if pc==0x9102:
                    self.assertEqual(bytes(actual.exception.mem[first+i] for i in range(4)),bytes(4))
                    with self.assertRaises(m.Fault) as changed:
                        m.execute(self.code,r,mem,deny_write=denied,_mutant='rollback')
                    self.assertNotEqual(snapshot(changed.exception),snapshot(expected.exception))
                    self.assertEqual(bytes(changed.exception.mem[first+i] for i in range(4)),
                                     bytes(mem[first+i] for i in range(4)))

    def test_identity_instruction_and_mutants(self):
        raw=bytearray(self.raw); raw[0]^=1
        with self.assertRaises(ValueError): m.code_from_bin(raw)
        r,mem=self.setup_case(1)
        for pc in m.CODE:
            bad=dict(self.code); bad[pc]=bytes([bad[pc][0]^1])+bad[pc][1:]
            with self.assertRaises(m.Fault) as e: m.execute(bad,r,mem)
            self.assertEqual((str(e.exception),e.exception.pc),('instruction',pc))
        for mutant in ('stride','store-width','lbu-width'):
            if mutant=='lbu-width':
                with self.assertRaises(m.Fault) as e: m.execute(self.code,r,mem,_mutant=mutant)
                self.assertEqual((str(e.exception),e.exception.pc),('read',0x90f2))
            elif mutant=='stride':
                with self.assertRaises(m.Fault) as e: m.execute(self.code,r,mem,_mutant=mutant)
                self.assertEqual((str(e.exception),e.exception.pc,e.exception.events[-1]),
                                 ('write',0x90fe,('write',0x90fe,fixtures.T+12,4)))
            else:
                got=m.execute(self.code,r,mem,_mutant=mutant)
                self.assertNotEqual(got,oracle(r,mem))
                self.assertEqual(got[3][3],('write',0x90fe,fixtures.T+16,1))
        with self.assertRaises(ValueError): m.handoff((0x90de,tuple(r),mem,(),()))

if __name__=='__main__': unittest.main()
