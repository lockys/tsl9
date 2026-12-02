import json
import unittest
from hashlib import sha256
from unittest.mock import patch

import heap_release_resume_prev_flag as model
import heap_release_resume_handoff as handoff
import heap_release_prev_flag as old
import heap_release_entry as entry
import reference_40068 as ref
from test_heap_release_resume_handoff import PREFIX, ADDR
from test_heap_release_multi_join import setup


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def make(self, value):
        s, mem, initial = setup(0x1234)
        for i, b in enumerate((0x9999).to_bytes(4, 'little')):
            mem.data[ADDR+i] = b
        mem.map(0x1006, value.to_bytes(2, 'little'))
        s.run(self.heap, 100)
        u = handoff.Machine(s)
        u.run(self.heap, 3)
        self.assertEqual((s.pc, s.reason, s.trace), (model.START, 'fallthrough', PREFIX + [handoff.START, handoff.LOAD, handoff.BRANCH]))
        return model.Machine(u), mem, initial

    def test_cuts_and_independent_oracle(self):
        for value in (0, 1, 0x8000, 0xffff, 0x1234):
            for cut in range(3):
                with self.subTest(value=value, cut=cut):
                    p, mem, initial = self.make(value)
                    self.assertIs(p.regs, p.source.regs)
                    self.assertIs(p.memory, p.source.memory)
                    self.assertIs(p.trace, p.source.trace)
                    before = mem.data.copy()
                    regs = p.regs.copy()
                    prior = p.trace.copy()
                    events = mem.events.copy()
                    isolated = old.Machine(regs, mem)
                    p.run(self.heap, cut)
                    self.assertEqual(p.pc, [model.START, model.BRANCH, model.TAKEN if value else model.FALLTHROUGH][cut])
                    p.run(self.heap, 10)
                    regs[10] = value
                    self.assertEqual(p.regs, regs)
                    self.assertEqual(p.pc, model.TAKEN if value else model.FALLTHROUGH)
                    self.assertEqual(p.reason, 'taken' if value else 'fallthrough')
                    self.assertEqual(p.trace, prior + [model.START, model.BRANCH])
                    self.assertEqual(mem.events, events + [('read', 0x1006, 2)])
                    self.assertEqual(mem.data, before)
                    isolated.run(self.heap)
                    self.assertEqual((isolated.regs, isolated.pc, isolated.trace), (p.regs, p.pc, [model.START, model.BRANCH]))

    def test_fault_resume(self):
        for fault in ('exception', 'short', 'long', 'type', 'unaligned', 'unmapped'):
            with self.subTest(fault=fault):
                p, mem, _ = self.make(0x1234)
                if fault == 'unaligned': p.regs[13] += 1
                if fault == 'unmapped': del mem.data[0x1006]
                regs, trace, events = p.regs.copy(), p.trace.copy(), mem.events.copy()
                read = mem.read
                if fault in ('exception', 'short', 'long', 'type'):
                    def bad(addr, size):
                        data = read(addr, size)
                        mem.data[addr] = 0xab
                        if fault == 'exception': raise RuntimeError('backend')
                        return {'short': data[:1], 'long': data + b'x', 'type': bytearray(data)}[fault]
                    mem.read = bad
                with self.assertRaises((ValueError, RuntimeError, KeyError)): p.run(self.heap, 2)
                self.assertEqual((p.pc, p.regs, p.trace), (model.START, regs, trace))
                self.assertEqual(mem.events, events + ([] if fault == 'unaligned' else [('read', 0x1006, 2)]))
                if fault in ('exception', 'short', 'long', 'type'): self.assertEqual(mem.data[0x1006], 0xab)
                p.regs[13] = 0x1000
                mem.data[0x1006] = 0x34
                mem.read = read
                p.run(self.heap, 2)
                self.assertEqual((p.pc, p.regs[10], p.trace), (model.TAKEN, 0x1234, trace + [model.START, model.BRANCH]))

    def test_shared_fields_cannot_be_shadowed(self):
        p, mem, _ = self.make(1)
        for name in ('pc', 'reason', 'regs', 'memory', 'trace', 'mem', 'events'):
            with self.subTest(name=name):
                with self.assertRaises(AttributeError): setattr(p, name, object())
        for name in ('pc', 'reason', 'regs', 'memory', 'trace'):
            self.assertIs(getattr(p, name), getattr(p.source, name))
        p.source.reason = 'external'
        self.assertEqual(p.reason, 'external')
        p.regs[5] = 123
        self.assertEqual(p.source.regs[5], 123)
        p.run(self.heap, 2)
        self.assertEqual((p.pc, p.reason), (model.TAKEN, 'taken'))
        self.assertIs(p.memory, p.source.memory)

    def test_reentry(self):
        for which in ('continuation', 'upstream', 'handoff'):
            for caught in (True, False):
                with self.subTest(which=which, caught=caught):
                    p, mem, _ = self.make(1)
                    read = mem.read
                    regs, trace = p.regs.copy(), p.trace.copy()
                    events, data = mem.events.copy(), mem.data.copy()
                    def callback(addr, size):
                        result = read(addr, size)
                        mem.data[addr] = 2
                        fn = {'continuation': lambda: p.run(self.heap, 1),
                              'upstream': lambda: p.upstream.run(self.heap, 1),
                              'handoff': lambda: model.Machine(p.upstream)}[which]
                        if caught:
                            with self.assertRaises(ValueError): fn()
                        else:
                            fn()
                        return result
                    mem.read = callback
                    if caught:
                        p.run(self.heap, 2)
                        self.assertEqual((p.pc, p.regs[10]), (model.TAKEN, 1))
                    else:
                        with self.assertRaises(ValueError): p.run(self.heap, 2)
                        data[0x1006] = 2
                        self.assertEqual((p.pc, p.reason, p.regs, p.trace, mem.events, mem.data),
                                         (model.START, None, regs, trace, events + [('read', 0x1006, 2)], data))
                        self.assertFalse(p._running)
                        self.assertFalse(p.upstream._running)
                        mem.read = read
                        p.run(self.heap, 2)
                        regs[10] = 2
                        self.assertEqual((p.pc, p.reason, p.regs, p.trace, mem.events, mem.data),
                                         (model.TAKEN, 'taken', regs, trace + [model.START, model.BRANCH],
                                          events + [('read', 0x1006, 2)] * 2, data))
                    self.assertFalse(p._running)
                    self.assertFalse(p.upstream._running)

    def test_guards_and_identity(self):
        s, mem, _ = setup(0x1234)
        for i, b in enumerate((0x9999).to_bytes(4, 'little')): mem.data[ADDR+i] = b
        s.run(self.heap, 100)
        u = handoff.Machine(s)
        with self.assertRaises(ValueError): model.Machine(u)
        u.run(self.heap, 2)
        with self.assertRaises(ValueError): model.Machine(u)
        u.run(self.heap, 1)
        p = model.Machine(u)
        with self.assertRaises(ValueError): model.Machine(u)
        for budget in (-1, True, 1.5):
            with self.assertRaises(ValueError): p.run(self.heap, budget)
        for i in range(len(self.heap)):
            bad = bytearray(self.heap); bad[i] ^= 1; bad = bytes(bad)
            with patch.object(entry, 'DIGEST', sha256(bad).hexdigest()):
                with self.assertRaises(ValueError): p.run(bad, 0)
        for pc, _ in model._PINS:
            bad = bytearray(self.heap); bad[pc-entry.ENTRY] ^= 1; bad = bytes(bad)
            with patch.object(model, '_IDENTITY', bad), patch.object(handoff, 'validate'):
                with self.assertRaisesRegex(ValueError, 'ledger'): model.validate(bad)

    def test_evidence(self):
        ops = json.loads((ref.ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_text(encoding='utf-8'))['selected_functions'][1]['operations']
        for pc, raw, op, standard in ((model.START, 'ea22', 'qk.c.lhu a0, 6(a3)', 'fld ft5, 152(sp)'), (model.BRANCH, '11e9', 'bnez a0, 0x200001ae', None)):
            item = next(x for x in ops if x['addr'] == pc)
            self.assertEqual((item['bytes'], item['opcode'], item.get('standard_decoder_opcode'), item['source_flash_PC']), (raw, op, standard, 0x40380 + pc - entry.ENTRY))


if __name__ == '__main__': unittest.main()
