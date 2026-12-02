"""Offline finite composition; no device, ABI, or reachability claims."""
import random
import unittest
import slice as pre
import after_8202 as post

MASK = 0xffffffff
G = 0x2000bee1
A = 0x2000bee8
GETTER = {0x8202: '17450020', 0x8206: '0345f5cd', 0x820a: '8280'}


def decode_getter(data, pinned=True):
    # Identity is checked independently of the prior and continuation decoders.
    if pinned:
        import hashlib
        if len(data) != 76800 or hashlib.sha256(data).hexdigest() != pre.SHA:
            raise ValueError('firmware identity')
    for pc, raw in GETTER.items():
        b = bytes.fromhex(raw)
        if data[pc-0x8000:pc-0x8000+len(b)] != b:
            raise ValueError('getter instruction at %#x' % pc)
    return {pc: bytes.fromhex(raw) for pc, raw in GETTER.items()}


def getter(code, mem, regs):
    if code != {pc: bytes.fromhex(raw) for pc, raw in GETTER.items()}:
        raise ValueError('unvalidated getter')
    r = regs.copy(); m = mem.copy(); events = []
    # Interpret instruction fields, including signed I-immediate and JALR masking.
    pc = 0x8202
    while True:
        ins = int.from_bytes(code[pc], 'little'); here = pc
        if ins & 3 != 3:
            if ins != 0x8082:
                raise ValueError('unsupported compressed instruction')
            pc = r[1] & ~1
            events.append(('ins', here, ins, pc))
            break
        op = ins & 0x7f; rd = (ins >> 7) & 31
        if op == 0x17:
            r[rd] = (pc + (ins & 0xfffff000)) & MASK
        elif op == 0x03 and (ins >> 12) & 7 == 4:
            rs1 = (ins >> 15) & 31; imm = ins >> 20
            if imm & 0x800: imm -= 0x1000
            addr = (r[rs1] + imm) & MASK
            value = m[addr]
            if not isinstance(value, int) or not 0 <= value <= 255:
                raise ValueError('invalid byte')
            r[rd] = value
            events.append(('read', addr, 1, value))
        else:
            raise ValueError('unsupported instruction')
        pc = (pc + 4) & MASK
        events.append(('ins', here, ins, pc))
    return r, m, events, pc


def compose(data, mem, regs, skip_jal=False):
    code = pre.decode(data)
    p = pre.run(code, mem, regs)
    events = list(p['trace'])
    if p['boundary'] != 'call':
        return p, events
    r = p['registers'].copy()
    pc = p['pc']
    ins = int.from_bytes(bytes.fromhex(code[pc]), 'little')
    if ins & 0x7f != 0x6f:
        raise ValueError('not JAL')
    rd = (ins >> 7) & 31
    offset = (((ins >> 31) & 1) << 20 | ((ins >> 21) & 0x3ff) << 1 |
              ((ins >> 20) & 1) << 11 | ((ins >> 12) & 0xff) << 12)
    if offset & (1 << 20): offset -= 1 << 21
    target = (pc + offset) & MASK
    link = (pc + 4) & MASK
    if target != p['target'] or rd != 1:
        raise ValueError('unexpected JAL target or link register')
    if not skip_jal:
        r[rd] = link
        events.append(('jal', pc, target, r[rd]))
    r, m, e, pc = getter(decode_getter(data), p['memory'], r)
    events.extend(e)
    if pc != link:
        return dict(registers=r, memory=m, pc=pc, boundary='getter-ret'), events
    q = post.run(post.decode(data), m, r)
    events.extend(q['trace'])
    return q, events


def oracle(mem, regs):
    r = regs.copy(); m = mem.copy(); t = []
    def store(addr, n, value):
        addr &= MASK
        for i in range(n): m[(addr+i)&MASK] = (value >> (8*i)) & 255
        t.append(('write', addr, n, value))
    def load(addr, n):
        addr &= MASK
        v = sum(m[(addr+i)&MASK] << (8*i) for i in range(n))
        t.append(('read', addr, n, v)); return v
    r[2] = (r[2]-16)&MASK
    store(r[2]+4, 4, r[9]); store(r[2]+12, 4, r[1]); store(r[2]+8, 4, r[8])
    r[9] = load(A, 1)
    if r[9] == r[10]:
        r[10] = 0
    else:
        r[8] = r[10]; r[1] = 0xab96
        t.append(('jal', 0xab92, 0x8202, 0xab96))
        r[10] = 0x2000c202
        t.append(('ins', 0x8202, 0x20004517, 0x8206))
        r[10] = load(G, 1)
        t.append(('ins', 0x8206, 0xcdf54503, 0x820a))
        t.append(('ins', 0x820a, 0x8082, 0xab96))
        if r[10]:
            r[10] = 150
            if r[8] != r[9]:
                if r[8] > r[9]: r[10] = 151
                return dict(registers=r, memory=m, pc=0xaba8, boundary='call', target=0x167a6), t
        r[15] = 0x2000bbac
        store(A, 1, r[8] & 255); r[10] = 1
    for reg, off in ((1,12),(8,8),(9,4)):
        r[reg] = load(r[2]+off, 4)
    r[2] = (r[2]+16)&MASK
    return dict(registers=r, memory=m, pc=0xabbe, boundary='indirect', target=r[1]&~1), t


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.data = pre.BIN.read_bytes()

    def check_case(self, sp, choice, current, value, ra):
        rng = random.Random((sp ^ choice ^ (value << 9) ^ ra) & MASK)
        r = [rng.getrandbits(32) for _ in range(32)]
        r[0]=0; r[2]=sp; r[10]=choice; r[1]=ra
        m = {A:current, G:value}
        oldm=m.copy(); oldr=r.copy()
        got, trace = compose(self.data,m,r)
        expected, et = oracle(m,r)
        for key in ('registers','memory','pc','boundary','target'):
            self.assertEqual(got[key],expected[key], (sp,choice,current,value,ra,key))
        self.assertEqual(trace,et)
        self.assertEqual((m,r),(oldm,oldr))

    def test_choices_and_values(self):
        for choice in range(256):
            for current in (choice, (choice+1)&255):
                for value in (0, 1, 255):
                    self.check_case(0x1000,choice,current,value,0x12345679)
        for value in range(256):
            self.check_case(0x1000,7,6,value,0x12345678)
        for choice in (0x100,0xffffffff,0x80000000):
            self.check_case(0x1000,choice,1,1,1)

    def test_alias_wrap_and_ra(self):
        # Entry sp-12..sp-1 contains the three saved words. Cover every byte
        # of each slot for both global addresses, plus word-address wrapping.
        for sp in ([0,1,4,8,12,15,16,0xfffffff8,0xffffffff] +
                   [(a+i)&MASK for a in (G,A) for i in range(1,13)]):
            for value in (0,1,255):
                for ra in (0,1,0xfffffffe,0xffffffff,0xab96,0xab97):
                    self.check_case(sp,42,9,value,ra)

    def test_getter_mutations_and_identity(self):
        for pc, raw in GETTER.items():
            off=pc-0x8000
            for i in range(len(bytes.fromhex(raw))):
                for bit in range(8):
                    d=bytearray(self.data); d[off+i] ^= 1<<bit
                    with self.assertRaises(ValueError): decode_getter(d,False)
            with self.assertRaises(ValueError): decode_getter(self.data[:off+len(bytes.fromhex(raw))-1],False)
        d=bytearray(self.data); d[0]^=1
        with self.assertRaises(ValueError): decode_getter(d)
        with self.assertRaises(ValueError): decode_getter(self.data[:-1])
        with self.assertRaises(ValueError): getter({}, {}, [0]*32)
        with self.assertRaises(KeyError): getter(decode_getter(self.data), {}, [0]*32)
        with self.assertRaises(ValueError): getter(decode_getter(self.data), {G:256}, [0]*32)

    def test_no_jal_mutant(self):
        r=[0]*32; r[2]=0x1000; r[1]=0x1235; r[10]=9
        m={A:8,G:0}
        good, events=compose(self.data,m,r)
        bad, mutant=compose(self.data,m,r,skip_jal=True)
        self.assertEqual(good['pc'],0xabbe)
        self.assertEqual((bad['boundary'],bad['pc']),('getter-ret',0x1234))
        self.assertNotEqual((good,events),(bad,mutant))
        expected, expected_events = oracle(m,r)
        for key in ('registers','memory','pc','boundary','target'):
            self.assertEqual(good[key], expected[key])
        self.assertEqual(events, expected_events)
        self.assertIn(('jal', 0xab92, 0x8202, 0xab96), events)
        self.assertIn(('ins', 0x820a, 0x8082, 0xab96), events)
        self.assertNotIn(('jal', 0xab92, 0x8202, 0xab96), mutant)

    def test_saved_ra_alias_changes_getter(self):
        # Saved ra's low byte overwrites G before the getter reads it.
        r = [0]*32; r[2] = G+4; r[10] = 9
        m = {A:8, G:255}
        for ra, value, boundary in ((0, 0, 'indirect'), (1, 1, 'call')):
            r[1] = ra
            got, events = compose(self.data, m, r)
            expected, expected_events = oracle(m, r)
            for key in ('registers','memory','pc','boundary','target'):
                self.assertEqual(got[key], expected[key])
            self.assertEqual(events, expected_events)
            self.assertIn(('read', G, 1, value), events)
            self.assertEqual(got['boundary'], boundary)

if __name__ == '__main__': unittest.main()
