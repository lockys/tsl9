import unittest
import probe
import f058_90b0_scan as m

T = m.entry.TABLE
KEY = 0xedf2


def put(mem, addr, value):
    for i in range(4): mem[(addr+i)&0xffffffff] = (value >> (8*i)) & 255


def oracle(r, initial, deny_read=(), deny_write=()):
    """Independent ordered word/byte ledger, including attempted fault access."""
    mem = dict(initial); events = []
    sp = r[2]; mask = 0xffffffff
    trace = (0xbd6e, 0xbd70, 0xbd72, 0xbd76, 0xbd7a, 0xf058,
             0xf08c, 0xf08e, 0xf092, 0xf096, 0xf098)
    def access(kind, pc, address, size, value=0):
        address &= mask
        events.append((kind, pc, address, size) + ((value & ((1 << (8*size))-1),) if kind == 'write' else ()))
        addresses = [(address+i)&mask for i in range(size)]
        deny = deny_write if kind == 'write' else deny_read
        if any(a not in mem or a in deny for a in addresses):
            raise m.ScanFault(pc, mem, events)
        if kind == 'write':
            for i, a in enumerate(addresses): mem[a] = (value >> (8*i)) & 255
        else:
            return sum(mem[a] << (8*i) for i, a in enumerate(addresses))
    access('write', 0xbd70, sp-4, 4, r[1])
    access('write', 0xbd76, 0x2000bf12, 1, r[10])
    access('write', 0xf096, sp-20, 4, 0xbd7e)
    access('write', 0x90ba, sp-40, 4, r[8])
    access('write', 0x90bc, sp-44, 4, r[9])
    access('write', 0x90be, sp-36, 4, 0xf09c)
    for i in range(15):
        if access('read', 0x90c6, T+4+12*i, 4) == KEY:
            state = (0x90cc, (sp-48)&mask, 0xf09c, i, T, KEY, 15, T+12*i)
            break
    else:
        ra = access('read', 0x9118, sp-36, 4)
        s0 = access('read', 0x911a, sp-40, 4)
        s1 = access('read', 0x911c, sp-44, 4)
        state = (ra & ~1, (sp-32)&mask, ra, s0, s1, 1, 15, T+180)
    return ('scan-boundary', state, mem, tuple(events), trace)


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (probe.ROOT / probe.BIN).read_bytes()
        cls.code = m.code_from_bin(cls.raw)

    def setup_case(self, match=None, sp=0x80001000):
        r = [0]*32; r[1] = 0x13579bdf; r[2] = sp
        r[8] = 0x87654321; r[9] = 0xaabbccdd
        mem = {(sp-i)&0xffffffff: 0x55 for i in range(1, 49)}
        mem[0x2000bf12] = 0x77
        for i in range(15): put(mem, T+4+12*i, KEY if i == match else 0x10000+i)
        return r, mem

    def test_all_first_matches_and_absence(self):
        for match in list(range(15))+[None]:
            with self.subTest(match=match):
                r, mem = self.setup_case(match)
                if match is not None and match < 14: put(mem, T+4+12*14, KEY)
                before = mem.copy()
                actual = m.execute(self.code, r, mem)
                self.assertEqual(actual, oracle(r, mem))
                self.assertEqual(mem, before)
                kind, state, ram, ev, trace = actual
                self.assertEqual(kind, 'scan-boundary')
                self.assertEqual(trace[-1], 0xf098)
                reads = [e for e in ev if e[0] == 'read' and e[1] == 0x90c6]
                self.assertEqual(len(reads), 15 if match is None else match+1)
                self.assertEqual([x[2] for x in reads], [T+4+12*i for i in range(len(reads))])
                if match is None:
                    self.assertEqual(state[:6], (0xf09c, r[2]-32, 0xf09c, r[8], r[9], 1))
                else:
                    self.assertEqual((state[0], state[3], state[5]), (0x90cc, match, KEY))
                self.assertEqual(mem[T+4], (KEY if match == 0 else 0x10000) & 255)

    def test_stack_table_alias_and_prefix_data(self):
        # Entry save s0 lands on index 1, producing the first matching key.
        sp = T+16+40
        r, mem = self.setup_case(None, sp); r[8] = KEY
        before = mem.copy()
        actual = m.execute(self.code, r, mem)
        self.assertEqual(actual, oracle(r, mem))
        self.assertEqual(mem, before)
        _, state, ram, ev, _ = actual
        self.assertEqual((state[0], state[3]), (0x90cc, 1))
        self.assertEqual(m.entry.read(ram, T+16), KEY)
        # Prefix byte store aliases its own saved return-address word.
        r, mem = self.setup_case(sp=0x2000bf16)
        before = mem.copy()
        actual = m.execute(self.code, r, mem)
        self.assertEqual(actual, oracle(r, mem))
        self.assertEqual(mem, before)
        _, _, ram, ev, _ = actual
        self.assertEqual(ram[0x2000bf12], 0)
        self.assertEqual(ev[0][2], 0x2000bf12)
        self.assertEqual(ev[1][2], 0x2000bf12)

    def test_faults_and_atomicity(self):
        r, mem = self.setup_case()
        with self.assertRaises(m.Fault) as f:
            m.execute(self.code, r, mem, deny_write=(r[2]-4,))
        self.assertEqual(f.exception.pc, 0xbd70)
        for addr, pc in ((r[2]-40, 0x90ba), (T+4, 0x90c6), (T+16, 0x90c6), (r[2]-36, 0x9118)):
            with self.subTest(addr=addr):
                with self.assertRaises(m.ScanFault) as e:
                    m.execute(self.code, r, mem, **({'deny_write': (addr,)} if pc == 0x90ba else {'deny_read': (addr,)}))
                self.assertEqual(e.exception.pc, pc)
                self.assertEqual(e.exception.events[-1][2], addr)
                if pc == 0x90ba: self.assertEqual(e.exception.mem[addr], mem[addr])

    def test_exhaustive_scan_fault_ledger(self):
        r, original = self.setup_case()
        # All reads are reached only on the no-match path.
        accesses = [('write', r[2]-40), ('write', r[2]-44), ('write', r[2]-36)]
        accesses += [('read', T+4+12*i) for i in range(15)]
        accesses += [('read', r[2]-36), ('read', r[2]-40), ('read', r[2]-44)]
        for index, (kind, address) in enumerate(accesses):
            for byte in range(4):
                for missing in (False, True):
                    # Restore bytes were necessarily present and written by entry;
                    # no modeled operation can unmap them before the restore.
                    if missing and index >= 18:
                        continue
                    with self.subTest(index=index, byte=byte, missing=missing):
                        mem = original.copy(); bad = address+byte
                        kwargs = {}
                        if missing: del mem[bad]
                        else: kwargs['deny_'+kind] = (bad,)
                        before = mem.copy()
                        with self.assertRaises(m.ScanFault) as expected:
                            oracle(r, mem, **kwargs)
                        with self.assertRaises(m.ScanFault) as actual:
                            m.execute(self.code, r, mem, **kwargs)
                        a, e = actual.exception, expected.exception
                        self.assertEqual((a.pc, a.mem, a.events), (e.pc, e.mem, e.events))
                        self.assertEqual(mem, before)
                        self.assertEqual(a.events[-1][2], address)
                        if kind == 'write':
                            self.assertEqual([a.mem.get(address+i) for i in range(4)],
                                             [before.get(address+i) for i in range(4)])

    def test_identity_and_other_edge(self):
        raw = bytearray(self.raw); raw[0] ^= 1
        with self.assertRaises(ValueError): m.code_from_bin(bytes(raw))
        r, mem = self.setup_case(); r[10] = 1; r[3] = 0x4000
        put(mem, 0x4054, 0x5000); mem[0x5003] = 0
        self.assertEqual(m.execute(self.code, r, mem)[:2], ('other-edge', 0xf088))
        bad = dict(self.code); bad[0xf098] = b'\0'*4
        r[10] = 0
        with self.assertRaises(m.Fault): m.execute(bad, r, mem)

if __name__ == '__main__': unittest.main()
