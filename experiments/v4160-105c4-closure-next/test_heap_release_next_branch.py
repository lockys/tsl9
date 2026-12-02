import json
import unittest
from hashlib import sha256
from unittest.mock import patch

import heap_release_next_branch as model
import heap_release_restore_tail as previous
import heap_release_entry as entry
import reference_40068 as ref
import test_heap_release_head_step as head_tests

ADDRESS = 0x20003190
TAIL = [0x200001b4, 0x200001b8, 0x200001bc]


def oracle(regs, data, trace, events):
    """Independent state transition over a copied byte map at the boundary."""
    regs = regs.copy(); data = data.copy(); trace = trace.copy(); events = events.copy()
    regs[13] = 0x20003000
    trace.append(0x200001b4)
    regs[13] = sum(data[ADDRESS + i] << (8*i) for i in range(4))
    events.append(('read', ADDRESS, 4))
    trace.extend((0x200001b8, 0x200001bc))
    pc = 0x200001d8 if regs[14] == regs[13] else 0x200001c0
    return regs, data, trace, events, pc


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def setup_real(self, special):
        old, mem = head_tests.Tests().setup()
        mem.map(ADDRESS, special.to_bytes(4, 'little'))
        return model.Machine(old.regs, mem), mem

    def test_evidence_and_mutation(self):
        ops = json.loads((ref.ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_text(encoding='utf-8'))['selected_functions'][1]['operations']
        expected_ops = {model.START: ('lui', 13, 0x20003000),
                        model.LOAD: ('lw', 13, 13, 400),
                        model.BRANCH: ('beq', 14, 13, 0x200001d8)}
        for pc, raw in model.LEDGER.items():
            row = next(x for x in ops if x['addr'] == pc)
            self.assertEqual((row['bytes'], row['source_flash_PC']), (raw.hex(), 0x40380 + pc-entry.ENTRY))
            self.assertEqual(model.decode(pc, raw), expected_ops[pc])
            for i in range(len(raw)):
                changed = bytearray(self.heap)
                changed[pc-entry.ENTRY+i] ^= 1
                with patch.object(previous, 'validate'):
                    with self.assertRaises(ValueError): model.validate(bytes(changed))
        for i in range(len(self.heap)):
            changed = bytearray(self.heap); changed[i] ^= 1; changed = bytes(changed)
            with patch.object(entry, 'DIGEST', sha256(changed).hexdigest()):
                with self.assertRaises(ValueError): model.validate(changed)

    def test_real_entry_both_branches_full_state(self):
        for special in (0x1008, 0x12345678):
            with self.subTest(special=special):
                s, m = self.setup_real(special)
                baseline = previous.Machine(s.regs, m).run(self.heap)
                self.assertEqual(baseline.pc, model.START)
                expected = oracle(baseline.regs, m.data, baseline.trace, m.events)
                s, m = self.setup_real(special); s.run(self.heap)
                self.assertEqual((s.regs, m.data, s.trace, m.events, s.pc), expected)
                self.assertEqual(s.pc, model.TAKEN if special == 0x1008 else model.FALLTHROUGH)

    def test_isolated_boundary_and_alias(self):
        for special in (0x1008, 0x20003190):
            s, m = self.setup_real(special); s.pc = model.START; s.regs[14] = special
            expected = oracle(s.regs, m.data, s.trace, m.events)
            with patch.object(previous.Machine, 'run', return_value=s): s.run(self.heap)
            self.assertEqual((s.regs, m.data, s.trace, m.events, s.pc), expected)

    def test_real_entry_head_aliases_special_word(self):
        import test_heap_release_loop_step as fixture
        def make():
            old, mem = fixture.Tests().setup_state(ADDRESS, 0xffffffff, ADDRESS + 8, ADDRESS + 8)
            mem.map(0x200031a2, b'\x02\0')
            return model.Machine(old.regs, mem), mem
        s, m = make()
        baseline = previous.Machine(s.regs, m).run(self.heap)
        self.assertEqual(baseline.pc, model.START)
        expected = oracle(baseline.regs, m.data, baseline.trace, m.events)
        s, m = make(); s.run(self.heap)
        self.assertEqual((s.regs, m.data, s.trace, m.events, s.pc), expected)
        self.assertEqual(s.pc, model.TAKEN)
        self.assertEqual(m.events[-1], ('read', ADDRESS, 4))

    def test_fault_after_lui_real_entry(self):
        for kind in ('exception', 'short', 'long', 'unmapped'):
            with self.subTest(kind=kind):
                base, bm = self.setup_real(0x1008)
                base = previous.Machine(base.regs, bm).run(self.heap)
                expected_regs = base.regs.copy(); expected_regs[13] = 0x20003000
                s, m = self.setup_real(0x1008)
                if kind == 'unmapped':
                    del bm.data[ADDRESS+3]; del m.data[ADDRESS+3]
                read = m.read
                def fault(addr, n):
                    if addr == ADDRESS and kind == 'exception':
                        m.events.append(('read', addr, n)); raise ValueError('fault')
                    data = read(addr, n)
                    if addr == ADDRESS and kind == 'short': return data[:-1]
                    if addr == ADDRESS and kind == 'long': return data + b'\0'
                    return data
                m.read = fault
                with self.assertRaises(ValueError): s.run(self.heap)
                self.assertEqual(s.pc, model.LOAD)
                self.assertEqual(s.regs, expected_regs)
                self.assertEqual(s.trace, base.trace + [model.START])
                self.assertEqual(m.events, bm.events + [('read', ADDRESS, 4)])
                self.assertEqual(m.data, bm.data)

    def test_distinct_taken_boundaries(self):
        s, m = self.setup_real(0x1008)
        s.run(self.heap)
        self.assertEqual(s.pc, 0x200001d8)
        self.assertIn(model.BRANCH, s.trace)
        self.assertNotIn(0x20000122, s.trace)
        # A prior bounds exit already completed the restore.
        import test_heap_release_loop_step as fixture
        old, m = fixture.Tests().setup_state(0x1000, 0x1000, 1, 0x1008)
        completed = model.Machine(old.regs, m).run(self.heap)
        self.assertEqual(completed.pc, 0x20000126)
        self.assertEqual(completed.trace.count(0x20000122), 1)

    def test_earlier_exit_is_not_continued(self):
        import test_heap_release_loop_step as fixture
        old, m = fixture.Tests().setup_state(0x1000, 0x1000, 1, 0x1008)
        s = model.Machine(old.regs, m).run(self.heap)
        self.assertEqual(s.pc, 0x20000126)
        self.assertNotIn(model.START, s.trace)


if __name__ == '__main__': unittest.main()
