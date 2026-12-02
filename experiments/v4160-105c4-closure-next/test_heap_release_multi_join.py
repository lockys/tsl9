import unittest
from hashlib import sha256
from unittest.mock import patch
import heap_release_multi_join as model
import heap_release_counter_step as counter
import heap_release_entry as entry
import reference_40068 as ref
from test_heap_release_nonzero_prefix import Memory

H = counter.IDENTITY
B = 0x20000000


def setup(flag):
    r = list(range(32)); r[6] = 0xffffffff; r[10] = 0x2008
    r[15] = 0x1000; r[28] = 0x7777
    m = Memory(); m.map(0x1000, (0x2000).to_bytes(4, 'little'))
    m.map(0x2000, (0x3000).to_bytes(4, 'little') + b'\x34\x12' + flag.to_bytes(2, 'little'))
    m.map(0x200031a2, b'\xfe\xff'); m.map(0x20002fa4, b'\xff')
    m.map(0x20003190, (0x9999).to_bytes(4, 'little'))
    return model.Machine(r, m), m, r


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global H
        H = entry.checked_heap(ref.CARRIER.read_bytes())
        if H != counter.IDENTITY:
            raise AssertionError('carrier identity')

    def test_rehashed_one_bit_per_byte_rejected(self):
        for i in range(len(H)):
            data = bytearray(H); data[i] ^= 1; data = bytes(data)
            with self.subTest(byte=i), patch.object(entry, 'DIGEST', sha256(data).hexdigest()):
                with self.assertRaises(ValueError):
                    model.Machine([0] * 32, Memory()).run(data, 0)

    def test_live_counter_base_at_both_instructions(self):
        for pc in (0x162, 0x168):
            with self.subTest(pc=pc):
                s, m, _ = setup(0x8001)
                while s.pc != B + pc:
                    s.run(H, 1)
                s.regs[12] = 0x505c
                m.map(0x5000, b'\x42')
                s.run(H, 1)
                if pc == 0x162:
                    self.assertEqual((s.regs[14], m.events[-1]), (0x42, ('read', 0x5000, 1)))
                else:
                    self.assertEqual((m.data[0x5000], m.events[-1]), (0, ('write', 0x5000, b'\x00')))

    def test_independent_expected_and_handoff(self):
        for flag in (0x8001, 0x1234):
            with self.subTest(flag=flag):
                s, m, r = setup(flag)
                before = m.data.copy()
                s.run(H, 100)
                pcs = [0x13c,0x140,0x144,0x148,0x1de,0x1e0,0x1e2,
                       0x13c,0x140,0x144,0x148,0x14c,0x150,0x154,0x156,0x158,0x15a]
                if flag == 0x8001: pcs += [0x15e,0x162,0x166,0x168]
                pcs += [0x16c,0x170,0x174,0x176,0x178,0x17c,0x180,0x182,0x184,0x186,0x188]
                self.assertEqual(s.trace, [B+x for x in pcs])
                r[13]=0x1000; r[15]=0x2000; r[17]=0x3000; r[10]=0x2000319c
                r[12]=0x2000319c; r[11]=0x1234; r[14]=0x1232
                self.assertEqual(s.regs, r)
                events = [('read',0x1000,4),('read',0x2000,4),('read',0x2006,2)]
                if flag == 0x8001:
                    events += [('read',0x20002fa4,1),('write',0x20002fa4,b'\x00')]
                    before[0x20002fa4] = 0
                events += [('read',0x2004,2),('read',0x200031a2,2),('write',0x2006,b'\0\0'),('write',0x200031a2,b'\x32\x12')]
                before[0x2006]=before[0x2007]=0; before[0x200031a2]=0x32; before[0x200031a3]=0x12
                self.assertEqual((s.pc,s.reason,m.events,m.data),(B+0x18c,'fallthrough',events,before))
                s.run(H, 100); self.assertEqual(m.events, events)
                p = s.handoff_prev()
                self.assertEqual((p.pc,p.regs,p.trace,m.events,m.data), (B+0x18c,r,[],events,before))
                p.run(H)
                r[10] = 0x9999
                self.assertEqual((p.pc,p.regs,p.trace,m.events,m.data),
                                 (B+0x198,r,[B+0x18c,B+0x190,B+0x194],events+[('read',0x20003190,4)],before))
                with self.assertRaises(ValueError): s.handoff_prev()

    def test_every_budget_cut_and_fault(self):
        for flag in (0x8001, 0x1234):
            for taken in (False, True):
                ref, rm, _ = setup(flag)
                if taken: ref.regs[28] = 0x2000
                ref.run(H,100)
                self.assertEqual(ref.pc, B + (0x1ae if taken else 0x18c))
                for cut in range(len(ref.trace)):
                    s,m,_ = setup(flag)
                    if taken: s.regs[28] = 0x2000
                    s.run(H,cut)
                    self.assertEqual(s.pc,ref.trace[cut]); s.run(H,100)
                    self.assertEqual((s.pc,s.regs,s.trace,m.events,m.data),(ref.pc,ref.regs,ref.trace,rm.events,rm.data))
        ref, rm, _ = setup(0x8001); ref.run(H,100)
        s,m,_=setup(0x8001); del m.data[0x200031a3]
        with self.assertRaises(ValueError): s.run(H,100)
        self.assertEqual(s.pc,B+0x176)
        self.assertEqual(m.data[0x20002fa4],0)
        m.map(0x200031a3,b'\xff'); s.run(H,100)
        self.assertEqual(s.trace,ref.trace); self.assertEqual(m.data,rm.data)

    def test_faults_and_retries(self):
        # Snapshot before the faulting instruction; its attempted event is explicit.
        cases = ((0x162,'short'), (0x168,'write'), (0x168,'partial'), (0x174,'short'),
                 (0x176,'short'), (0x178,'partial'), (0x186,'partial'))
        for pc, kind in cases:
            with self.subTest(pc=pc, kind=kind):
                s, m, _ = setup(0x8001)
                while s.pc != B + pc: s.run(H, 1)
                regs, trace, events, data = s.regs.copy(), s.trace.copy(), m.events.copy(), m.data.copy()
                read, write = m.read, m.write
                attempt = []
                if kind == 'short':
                    def bad_read(addr, size):
                        attempt.append(('read', addr, size))
                        return read(addr, size)[:-1]
                    m.read = bad_read
                else:
                    def bad_write(addr, value):
                        attempt.append(('write', addr, value))
                        m.events.append(('write', addr, value))
                        if kind == 'partial': m.data[addr] = value[0]
                        raise ValueError('injected write fault')
                    m.write = bad_write
                with self.assertRaises(ValueError): s.run(H, 1)
                self.assertEqual(len(attempt), 1)
                if kind == 'partial': data[attempt[0][1]] = attempt[0][2][0]
                self.assertEqual((s.pc,s.regs,s.trace,m.events,m.data),
                                 (B+pc,regs,trace,events+attempt,data))
                m.read, m.write = read, write
                s.run(H,100)
                expected, em, _ = setup(0x8001); expected.run(H,100)
                # Retry logs the failed attempt in addition to normal events.
                self.assertEqual((s.pc,s.regs,s.trace,m.events,m.data),
                                 (expected.pc,expected.regs,expected.trace,
                                  em.events[:len(events)]+attempt+em.events[len(events):],em.data))

    def test_handoff_taken_destination(self):
        s,m,_ = setup(0x1234)
        for i, b in enumerate((0x2000).to_bytes(4, 'little')): m.data[0x20003190+i] = b
        s.run(H,100)
        regs, events, data = s.regs.copy(), m.events.copy(), m.data.copy()
        p = s.handoff_prev()
        self.assertEqual((p.pc,p.regs,p.trace,m.events,m.data),(B+0x18c,regs,[],events,data))
        p.run(H); regs[10] = 0x2000
        self.assertEqual((p.pc,p.regs,p.trace,m.events,m.data),
                         (B+0x1ae,regs,[B+0x18c,B+0x190,B+0x194],events+[('read',0x20003190,4)],data))

    def test_handoff_fault_cannot_resume(self):
        s,m,_ = setup(0x1234); s.run(H,100)
        initial_regs = s.regs.copy(); initial_trace = s.trace.copy()
        events, data = m.events.copy(), m.data.copy()
        del m.data[0x20003193]; del data[0x20003193]
        p = s.handoff_prev()
        with self.assertRaises(ValueError): p.run(H)
        r = initial_regs.copy(); r[10] = 0x20003000
        expected_events = events + [('read',0x20003190,4)]
        self.assertEqual((p.pc,p.regs,p.trace,m.events,m.data),
                         (B+0x190,r,[B+0x18c],expected_events,data))
        m.map(0x20003193,b'\x00'); data[0x20003193] = 0
        with self.assertRaisesRegex(ValueError, 'isolated pc'): p.run(H)
        with self.assertRaises(ValueError): s.handoff_prev()
        self.assertEqual((p.pc,p.regs,p.trace,m.events,m.data,s.regs,s.trace),
                         (B+0x190,r,[B+0x18c],expected_events,data,initial_regs,initial_trace))

    def test_alias_and_taken(self):
        s,m,r=setup(0x1234)
        # Make join's source and destination halfword the same location.
        s.regs[15]=0x2000319c; s.regs[10]=0x200031a4; s.regs[28]=0x2000319c
        for i, value in enumerate((0x20004000).to_bytes(4,'little')+b'\x03\x00\x04\x00'):
            m.data[0x2000319c+i] = value
        s.run(H,100)
        self.assertEqual((s.pc,s.reason),(B+0x1ae,'taken'))
        self.assertEqual(m.events[-4:],[('read',0x200031a0,2),('read',0x200031a2,2),('write',0x200031a2,b'\0\0'),('write',0x200031a2,b'\x07\x00')])
        self.assertEqual(m.data[0x200031a2],7)
        with self.assertRaises(ValueError): s.handoff_prev()

if __name__ == '__main__': unittest.main()
