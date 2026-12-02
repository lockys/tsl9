import json
import unittest
from hashlib import sha256
from unittest.mock import patch

import heap_release_multi_loop as model
import heap_release_entry as entry
import heap_release_loop_step as old
import heap_release_bounds as bounds
import reference_40068 as ref
from test_heap_release_nonzero_prefix import Memory


EXPECTED_PINS = ((0x2000013c, '63fe6708'), (0x20000140, '83a80700'),
                 (0x20000144, '636df508'), (0x20000148, '63eba808'),
                 (0x200001de, 'be86'), (0x200001e0, 'c687'),
                 (0x200001e2, 'a9bf'))


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def state(self, head=0x1000, limit=0xffffffff, target=1):
        r = list(range(32)); r[15] = head; r[6] = limit; r[10] = target
        m = Memory()
        return model.Machine(r, m), m, r

    def test_pins_evidence_and_mutations(self):
        evidence = json.loads((ref.ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_text(encoding='utf-8'))
        ops = {x['addr']: x for x in evidence['selected_functions'][1]['operations']}
        self.assertEqual(model._PINS, EXPECTED_PINS)
        for pc, raw in EXPECTED_PINS:
            self.assertEqual(ops[pc]['bytes'], raw)
            self.assertNotIn('conditional_Xwchc', ops[pc])
            for i in range(len(bytes.fromhex(raw))):
                changed = bytearray(self.heap); changed[pc-entry.ENTRY+i] ^= 1; changed = bytes(changed)
                with patch.object(entry, 'DIGEST', sha256(changed).hexdigest()):
                    with self.assertRaisesRegex(ValueError, 'ledger'):
                        model.validate(changed)
        with patch.dict(old.LEDGER, {}, clear=True), patch.dict(bounds.LEDGER, {}, clear=True):
            model.validate(self.heap)
        with self.assertRaisesRegex(ValueError, 'immutable'): model.validate(bytearray(self.heap))

    def test_two_rounds_then_non_loop(self):
        s, m, r = self.state(target=0x2500)
        m.map(0x1000, (0x2000).to_bytes(4, 'little'))
        m.map(0x2000, (0x3000).to_bytes(4, 'little'))
        s.run(self.heap, 50)
        self.assertEqual(s.trace, [0x2000013c,0x20000140,0x20000144,0x20000148,0x200001de,0x200001e0,0x200001e2,
                                   0x2000013c,0x20000140,0x20000144,0x20000148])
        r[13], r[15], r[17] = 0x1000, 0x2000, 0x3000
        self.assertEqual(s.regs, r)
        self.assertEqual((s.pc, s.reason), (0x2000014c, 'non-loop'))
        self.assertEqual(m.events, [('read', 0x1000, 4), ('read', 0x2000, 4)])

    def test_cycle_budget_and_resume(self):
        s, m, r = self.state()
        m.map(0x1000, (0x2000).to_bytes(4, 'little'))
        m.map(0x2000, (0x1000).to_bytes(4, 'little'))
        s.run(self.heap, 12)
        self.assertEqual(s.trace, [0x2000013c,0x20000140,0x20000144,0x200001de,0x200001e0,0x200001e2]*2)
        self.assertEqual((s.pc, s.reason), (0x2000013c, 'budget'))
        r[13], r[15], r[17] = 0x2000, 0x1000, 0x1000
        self.assertEqual(s.regs, r)
        self.assertEqual(m.events, [('read',0x1000,4), ('read',0x2000,4)])
        s.run(self.heap, 2)
        self.assertEqual((s.pc, s.reason), (0x20000144, 'budget'))
        self.assertEqual(m.events[-1], ('read',0x1000,4))

    def test_bounds_and_unsigned_wrap(self):
        for head, limit in [(0, 0), (0xffffffff, 0xffffffff), (0x80000000, 0x7fffffff)]:
            s, m, r = self.state(head, limit)
            s.run(self.heap, 1)
            self.assertEqual((s.pc,s.reason,s.trace,s.regs,m.events), (0x200001d8,'bounds',[0x2000013c],r,[]))
        s, m, r = self.state(0xfffffffc, 0xffffffff, 1)
        m.map(0xfffffffc, (0).to_bytes(4,'little')); m.map(0, (0xfffffffc).to_bytes(4,'little'))
        s.run(self.heap, 12)
        self.assertEqual(m.events, [('read',0xfffffffc,4),('read',0,4)])
        self.assertEqual((s.pc,s.reason), (0x2000014c,'non-loop'))

    def test_faults_and_read_alias(self):
        for kind in ('unaligned','unmapped','short','long'):
            s, m, r = self.state(head=0x1001 if kind == 'unaligned' else 0x1000)
            if kind in ('short','long'):
                m.map(0x1000, bytes(4)); read = m.read
                def bad(a, n):
                    x = read(a,n)
                    return x[:-1] if kind == 'short' else x+b'0'
                m.read = bad
            with self.subTest(kind=kind), self.assertRaises(ValueError): s.run(self.heap, 10)
            self.assertEqual((s.pc,s.trace,s.regs), (0x20000140,[0x2000013c],r))
            self.assertEqual(m.events, [] if kind == 'unaligned' else [('read',0x1000,4)])
        s, m, _ = self.state(target=1)
        m.map(0x1000, (0x1000).to_bytes(4,'little'))
        before = m.data.copy(); s.run(self.heap, 12)
        self.assertEqual(m.events, [('read',0x1000,4)]*2)
        self.assertEqual(m.data, before)

    def test_second_comparison_boundaries_and_alias(self):
        for target, successor, expected in ((0x1000, 0x1000, 'non-loop'),
                                             (0x1001, 0x1000, 'budget'),
                                             (0x1000, 0xffffffff, 'non-loop')):
            s, m, _ = self.state(target=target)
            m.map(0x1000, successor.to_bytes(4, 'little'))
            s.run(self.heap, 4)
            self.assertEqual(s.reason, expected)
        s, m, _ = self.state(head=0x20003194, target=1)
        m.alias = True
        m.map(entry.PORT, (0x20003194).to_bytes(4, 'little'))
        before = m.data.copy()
        s.run(self.heap, 12)
        self.assertEqual(m.events, [('read', 0x20003194, 4)] * 2)
        self.assertEqual(m.data, before)
        self.assertEqual(s.regs[15], 0x20003194)

    def test_all_pause_points_match_single_run(self):
        # Cover both conditional branches, back edges, a cycle, and both exits.
        scenarios = ((1, 0xffffffff, {0x1000: 0x2000, 0x2000: 0x1000}, 24),
                     (0x2500, 0xffffffff, {0x1000: 0x2000, 0x2000: 0x3000}, 30),
                     (1, 0x2000, {0x1000: 0x2000}, 30))
        covered = set()
        for target, limit, words, total in scenarios:
            def setup():
                s, m, _ = self.state(limit=limit, target=target)
                for address, value in words.items():
                    m.map(address, value.to_bytes(4, 'little'))
                return s, m
            reference, memory = setup()
            reference.run(self.heap, total)
            expected = (reference.pc, reference.reason, reference.regs, reference.trace,
                        memory.events, memory.data)
            for cut in range(len(reference.trace)):
                with self.subTest(target=target, limit=limit, cut=cut):
                    s, m = setup()
                    s.run(self.heap, cut)
                    self.assertEqual(s.reason, 'budget')
                    self.assertEqual(s.pc, reference.trace[cut])
                    covered.add(s.pc)
                    s.run(self.heap, total - cut)
                    self.assertEqual((s.pc, s.reason, s.regs, s.trace, m.events, m.data), expected)
        self.assertEqual(covered, {pc for pc, _ in EXPECTED_PINS})

    def test_fault_repair_resume(self):
        s, m, _ = self.state(target=0x2500)
        m.map(0x1000, (0x2000).to_bytes(4, 'little'))
        with self.assertRaisesRegex(ValueError, 'unmapped read'):
            s.run(self.heap, 30)
        self.assertEqual(s.pc, 0x20000140)
        self.assertEqual(s.trace, [0x2000013c, 0x20000140, 0x20000144, 0x20000148,
                                   0x200001de, 0x200001e0, 0x200001e2, 0x2000013c])
        self.assertEqual(m.events, [('read', 0x1000, 4), ('read', 0x2000, 4)])
        m.map(0x2000, (0x3000).to_bytes(4, 'little'))
        s.run(self.heap, 30)
        reference, rm, _ = self.state(target=0x2500)
        rm.map(0x1000, (0x2000).to_bytes(4, 'little'))
        rm.map(0x2000, (0x3000).to_bytes(4, 'little'))
        reference.run(self.heap, 30)
        self.assertEqual((s.pc, s.reason, s.regs, s.trace, m.data),
                         (reference.pc, reference.reason, reference.regs, reference.trace, rm.data))
        self.assertEqual((s.pc, s.reason), (0x2000014c, 'non-loop'))
        self.assertEqual(m.events, [('read', 0x1000, 4), ('read', 0x2000, 4),
                                    ('read', 0x2000, 4)])
        self.assertEqual(m.events[:1] + m.events[2:], rm.events)

    def test_budget_validation(self):
        s, m, r = self.state()
        for budget in (-1, True, 1.5):
            with self.assertRaisesRegex(ValueError, 'budget'): s.run(self.heap, budget)
        s.run(self.heap, 0)
        self.assertEqual((s.pc,s.trace,s.regs,s.reason), (0x2000013c,[],r,'budget'))


if __name__ == '__main__': unittest.main()
