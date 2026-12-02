import unittest
from hashlib import sha256
from unittest.mock import patch

import heap_release_resume_handoff as model
import heap_release_prev_branch as prev
import heap_release_entry as entry
import reference_40068 as ref
from test_heap_release_multi_join import setup

B = 0x20000000
ADDR = 0x20003190
PREFIX = [B+x for x in (0x13c,0x140,0x144,0x148,0x1de,0x1e0,0x1e2,
          0x13c,0x140,0x144,0x148,0x14c,0x150,0x154,0x156,0x158,0x15a,
          0x16c,0x170,0x174,0x176,0x178,0x17c,0x180,0x182,0x184,0x186,0x188)]
EVENTS = [('read',0x1000,4),('read',0x2000,4),('read',0x2006,2),
          ('read',0x2004,2),('read',0x200031a2,2),('write',0x2006,b'\0\0'),
          ('write',0x200031a2,b'\x32\x12')]


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def make(self, value):
        s, m, r = setup(0x1234)
        for i, byte in enumerate(value.to_bytes(4, 'little')):
            m.data[ADDR+i] = byte
        s.run(self.heap, 100)
        self.assertEqual((s.pc, s.trace, m.events), (model.START, PREFIX, EVENTS))
        p = model.Machine(s)
        self.assertIs(p.regs, s.regs)
        self.assertIs(p.memory, s.memory)
        self.assertIs(p.trace, s.trace)
        return p, m, r

    def expected(self, p, m, initial, value, extra=()):
        r = initial.copy()
        r[13]=0x1000; r[15]=0x2000; r[17]=0x3000; r[10]=value
        r[12]=0x2000319c; r[11]=0x1234; r[14]=0x1232
        self.assertEqual(p.regs, r)
        self.assertEqual(p.pc, model.TAKEN if value == 0x2000 else model.FALLTHROUGH)
        self.assertEqual(p.trace, PREFIX + [model.START, model.LOAD, model.BRANCH])
        self.assertEqual(m.events, EVENTS + list(extra) + [('read',ADDR,4)])
        self.assertEqual(bytes(m.data[0x2006+i] for i in range(2)), b'\0\0')
        self.assertEqual(bytes(m.data[0x200031a2+i] for i in range(2)), b'\x32\x12')

    def test_cuts_fixed_oracle_and_prev(self):
        for value in (0x2000, 0x9999, 0, 0xffffffff):
            for cut in range(4):
                with self.subTest(value=value, cut=cut):
                    p,m,r = self.make(value)
                    original = p.regs.copy()
                    pm = prev.Machine(original, p.memory)
                    before = m.data.copy()
                    p.run(self.heap,cut)
                    self.assertEqual(p.pc, [model.START, model.LOAD, model.BRANCH,
                                           model.TAKEN if value == 0x2000 else model.FALLTHROUGH][cut])
                    p.run(self.heap,10)
                    self.expected(p,m,r,value)
                    self.assertEqual(m.data,before)
                    pm.run(self.heap)
                    self.assertEqual((pm.regs, pm.pc, pm.trace),
                                     (p.regs,p.pc,[model.START,model.LOAD,model.BRANCH]))

    def test_fault_retry_and_side_effect(self):
        for fault in ('exception','short0','short3','long'):
            with self.subTest(fault=fault):
                p,m,r = self.make(0x9999)
                read = m.read
                def bad(addr,size):
                    data = read(addr,size)
                    m.data[addr+1] = 0xa5
                    if fault == 'exception': raise RuntimeError('backend')
                    return {'short0': b'', 'short3': data[:3], 'long': data+b'X'}[fault]
                m.read = bad
                with self.assertRaises((ValueError, RuntimeError)): p.run(self.heap,10)
                self.assertEqual((p.pc,p.regs[10],p.trace,m.events),
                                 (model.LOAD,0x20003000,PREFIX+[model.START],EVENTS+[('read',ADDR,4)]))
                self.assertEqual(m.data[ADDR+1],0xa5)
                m.read = read
                p.run(self.heap,10)
                self.expected(p,m,r,0xa599, [('read',ADDR,4)])

    def test_reentrant_backend_callback(self):
        for caught in (True, False):
            with self.subTest(caught=caught):
                p, m, initial = self.make(0x9999)
                read = m.read
                data_before = m.data.copy()
                regs_before = p.regs.copy()
                regs_before[10] = 0x20003000
                attempts = []

                def callback(addr, size):
                    data = read(addr, size)
                    attempts.append((p.pc, p.regs.copy(), p.trace.copy()))
                    if caught:
                        with self.assertRaisesRegex(ValueError, 'reentrant run'):
                            p.run(self.heap, 10)
                        self.assertEqual((p.pc, p.regs, p.trace), attempts[-1])
                    else:
                        p.run(self.heap, 10)
                    return data

                m.read = callback
                if caught:
                    p.run(self.heap, 10)
                    self.expected(p, m, initial, 0x9999)
                    self.assertEqual(len(attempts), 1)
                    self.assertEqual(m.data, data_before)
                    p.run(self.heap, 1)  # guard also clears on success
                else:
                    with self.assertRaisesRegex(ValueError, 'reentrant run'):
                        p.run(self.heap, 10)
                    self.assertEqual(len(attempts), 1)
                    self.assertEqual((p.pc, p.regs, p.trace, m.events, m.data),
                                     (model.LOAD, regs_before, PREFIX + [model.START],
                                      EVENTS + [('read', ADDR, 4)], data_before))
                    m.read = read
                    p.run(self.heap, 10)
                    self.expected(p, m, initial, 0x9999, [('read', ADDR, 4)])
                    self.assertEqual(m.data, data_before)

    def test_identity_ledger_and_handoff_guards(self):
        p,m,_ = self.make(0x9999)
        for i in range(len(self.heap)):
            bad = bytearray(self.heap); bad[i] ^= 1; bad = bytes(bad)
            with self.subTest(i=i), patch.object(entry,'DIGEST',sha256(bad).hexdigest()):
                with self.assertRaises(ValueError): p.run(bad,0)
        with self.assertRaises(ValueError): model.Machine(p.source)
        with self.assertRaises(ValueError): p.source.handoff_prev()
        for budget in (-1, True, 1.5):
            with self.assertRaises(ValueError): p.run(self.heap,budget)
        self.assertEqual((p.pc,p.trace,m.events),(model.START,PREFIX,EVENTS))
        # Independently exercise each instruction pin even if the identity guard is bypassed.
        for pc, raw in model._PINS:
            bad = bytearray(self.heap); bad[pc-entry.ENTRY] ^= 1; bad=bytes(bad)
            with patch.object(model,'_IDENTITY',bad), patch.object(prev,'validate'):
                with self.assertRaisesRegex(ValueError,'ledger'): model.validate(bad)


if __name__ == '__main__': unittest.main()
