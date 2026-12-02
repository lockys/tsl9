import json
import unittest
from unittest.mock import patch

import heap_release_coalesce_branch as model
import heap_release_next_branch as previous
import heap_release_entry as entry
import reference_40068 as ref
import test_heap_release_next_alias as fixture


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def make(self, value):
        old, mem = fixture.Tests().make()
        mem.map(0x100e, value.to_bytes(2, 'little'))
        return model.Machine(old.regs, mem), mem

    def expected(self, before, value):
        regs, data, trace, events, _ = fixture.Tests().expected(before)
        regs[13] = value
        trace += [0x200001c0, 0x200001c2]
        events += [('read', 0x100e, 2)]
        return regs, data, trace, events, 0x200001d8 if value else 0x200001c4

    def test_real_entry_complete_state(self):
        for value in (0, 1, 0x8000, 0xffff):
            with self.subTest(value=value):
                s, m = self.make(value); before = m.data.copy()
                s.run(self.heap)
                self.assertEqual((s.regs, m.data, s.trace, m.events, s.pc), self.expected(before, value))
                self.assertEqual(len(s.regs), 32)
                self.assertNotIn(s.pc, s.trace)

    def test_plain_byte_map_entry_both_branches(self):
        for value in (0, 1):
            with self.subTest(value=value):
                old, m = fixture.Tests().make(alias=False)
                for i, b in enumerate((0x12345678).to_bytes(4, 'little')):
                    m.data[fixture.WORD + i] = b
                m.map(0x100e, value.to_bytes(2, 'little'))
                before = m.data.copy()
                s = model.Machine(old.regs, m).run(self.heap)
                regs, data, trace, events, _ = fixture.Tests().expected(before, alias=False)
                regs[13] = value
                trace += [0x200001c0, 0x200001c2]
                events += [('read', 0x100e, 2)]
                self.assertEqual((s.regs, m.data, s.trace, m.events, s.pc),
                                 (regs, data, trace, events, 0x200001d8 if value else 0x200001c4))
                self.assertEqual(bytes(m.data[fixture.WORD+i] for i in range(4)), bytes.fromhex('78563412'))
                self.assertEqual(len(s.regs), 32)
                self.assertIn(0x200001bc, s.trace)
                self.assertNotIn(s.pc, s.trace)

    def test_ledger_evidence_and_mutations(self):
        ops = json.loads((ref.ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_text(encoding='utf-8'))['selected_functions'][1]['operations']
        for pc, raw, expected in ((0x200001c0, bytes.fromhex('7623'), ('qk.c.lhu', 13, 14, 6)), (0x200001c2, bytes.fromhex('99ea'), ('bnez', 13, 0x200001d8))):
            row = next(x for x in ops if x['addr'] == pc)
            self.assertEqual((row['bytes'], row['size'], row['source_flash_PC']), (raw.hex(), 2, 0x40380 + pc-entry.ENTRY))
            if pc == 0x200001c0:
                self.assertEqual((row['opcode'], row['type'], row['conditional_Xwchc'], row['standard_decoder_opcode']),
                                 ('qk.c.lhu a3, 6(a4)', 'load', True, 'fld ft6, 344(sp)'))
            else:
                self.assertEqual((row['opcode'], row['type']), ('bnez a3, 0x200001d8', 'cjmp'))
                w = int.from_bytes(raw, 'little')
                self.assertEqual((w & 3, (w >> 13) & 7, 8 + ((w >> 7) & 7)), (1, 7, 13))
                imm = (((w >> 12) & 1) << 8 | ((w >> 10) & 3) << 3 |
                       ((w >> 5) & 3) << 6 | ((w >> 3) & 3) << 1 | ((w >> 2) & 1) << 5)
                imm = (imm ^ 0x100) - 0x100
                self.assertEqual(pc + imm, 0x200001d8)
            self.assertEqual(model.decode(pc, raw), expected)
            for i in range(len(raw)):
                changed = bytearray(self.heap); changed[pc-entry.ENTRY+i] ^= 1
                with patch.object(previous, 'validate'):
                    with self.assertRaises(ValueError): model.validate(bytes(changed))

    def test_faults_preserve_partial_state(self):
        for kind in ('exception', 'short', 'long', 'unmapped'):
            with self.subTest(kind=kind):
                s, m = self.make(1); before = m.data.copy(); read = m.read
                if kind == 'unmapped':
                    del m.data[0x100f]; del before[0x100f]
                def fault(addr, size):
                    if addr == 0x100e and kind == 'exception':
                        m.events.append(('read', addr, size)); raise ValueError('fault')
                    v = read(addr, size)
                    if addr == 0x100e and kind == 'short': return v[:-1]
                    if addr == 0x100e and kind == 'long': return v + b'\0'
                    return v
                m.read = fault
                with self.assertRaises(ValueError): s.run(self.heap)
                regs, data, trace, events, _ = fixture.Tests().expected(before)
                self.assertEqual((s.regs, m.data, s.trace, m.events, s.pc),
                                 (regs, data, trace, events + [('read', 0x100e, 2)], 0x200001c0))

    def test_isolated_wrap_alignment_and_alias(self):
        for base, addr, value in ((0xfffffffa, 0, 0), (0xfffffffc, 2, 0xffff), (0x2000318a, 0x20003190, 1)):
            with self.subTest(base=base):
                s, m = self.make(7)
                if addr == 0x20003190:
                    value = int.from_bytes(bytes(m.data[addr+i] for i in range(2)), 'little')
                else:
                    m.map(addr, value.to_bytes(2, 'little'))
                s.regs[14] = base; s.regs[13] = 0xabcdef01; s.pc = model.START
                regs, data, events = s.regs.copy(), m.data.copy(), m.events.copy()
                regs[13] = value
                with patch.object(previous.Machine, 'run', return_value=s): s.run(self.heap)
                self.assertEqual((s.regs, m.data, s.trace, m.events, s.pc),
                    (regs, data, [0x200001c0, 0x200001c2], events + [('read', addr, 2)], 0x200001d8 if value else 0x200001c4))
        s, m = self.make(0); s.pc = model.START; s.regs[14] = 1
        regs, data, events = s.regs.copy(), m.data.copy(), m.events.copy()
        with patch.object(previous.Machine, 'run', return_value=s):
            with self.assertRaisesRegex(ValueError, 'unaligned read'): s.run(self.heap)
        self.assertEqual((s.regs, m.data, s.trace, m.events, s.pc), (regs, data, [], events, model.START))

    def test_earlier_branch_stops(self):
        old, m = fixture.Tests().make(alias=False)
        s = model.Machine(old.regs, m).run(self.heap)
        self.assertEqual(s.pc, 0x200001d8)
        self.assertNotIn(model.START, s.trace)


if __name__ == '__main__': unittest.main()
