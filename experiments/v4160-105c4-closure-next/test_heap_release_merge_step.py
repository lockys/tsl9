import json
import unittest
from unittest.mock import patch

import heap_release_merge_step as model
import heap_release_coalesce_branch as previous
import heap_release_entry as entry
import reference_40068 as ref
import test_heap_release_next_alias as fixture


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def make(self, flag=0, alias=False):
        old, mem = fixture.Tests().make(alias=alias)
        if not alias:
            mem.data.update(dict(zip(range(fixture.WORD, fixture.WORD + 4), bytes.fromhex('78563412'))))
        mem.map(0x1008, bytes.fromhex('44332211 0300') + flag.to_bytes(2, 'little'))
        return model.Machine(old.regs, mem), mem

    def test_entry_complete_state(self):
        for alias in (False, True):
            for flag in (0, 1):
                with self.subTest(alias=alias, flag=flag):
                    s, m = self.make(flag, alias); before = m.data.copy()
                    regs, data, trace, events, _ = fixture.Tests().expected(before, alias)
                    regs[13] = flag
                    trace += [0x200001c0, 0x200001c2]
                    events += [('read', 0x100e, 2)]
                    if not flag:
                        regs[13], regs[11], regs[14], regs[15] = 0x1000a, 3, 0x11223344, 0x40024000
                        data.update({0x1004: 10, 0x1005: 0, 0x1000: 0x44, 0x1001: 0x33, 0x1002: 0x22, 0x1003: 0x11, fixture.ACCOUNT: 9, fixture.ACCOUNT+1: 0})
                        trace += list(model.LEDGER)
                        events += [('read', 0x1004, 2), ('read', 0x100c, 2), ('read', 0x1008, 4),
                                   ('write', 0x1004, b'\x0a\0'), ('write', 0x1000, bytes.fromhex('44332211')),
                                   ('read', fixture.ACCOUNT, 2), ('write', fixture.ACCOUNT, b'\x09\0')]
                        if alias:
                            data[fixture.WORD], data[fixture.WORD+1] = 9, 0
                    s.run(self.heap)
                    self.assertEqual((s.regs, m.data, s.trace, m.events, s.pc),
                                     (regs, data, trace, events, 0x200001d8 if flag else model.STOP))
                    self.assertEqual(len(s.regs), 32)
                    self.assertNotIn(s.pc, s.trace)

    def test_evidence_and_isolated_mutation(self):
        ops = json.loads((ref.ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_text(encoding='utf8'))['selected_functions'][1]['operations']
        names = ['qk.c.lhu a3, 4(a5)', 'qk.c.lhu a1, 4(a4)', 'lw a4, 0(a4)', 'addi a3, a3, 8', 'add a3, a3, a1', 'qk.c.sh a3, 4(a5)', 'sw a4, 0(a5)', 'qk.c.lhu a5, 6(a2)', 'addi a5, a5, 8', 'qk.c.sh a5, 6(a2)', 'lui a5, 0x40024', 'j 0x20000122']
        for (pc, raw), name in zip(model.LEDGER.items(), names):
            row = next(x for x in ops if x['addr'] == pc)
            self.assertEqual((row['bytes'], row['size'], row['opcode'], row['source_flash_PC']), (raw.hex(), len(raw), name, 0x40380 + pc-entry.ENTRY))
            if name.startswith('qk.'):
                self.assertTrue(row['conditional_Xwchc'])
                self.assertTrue(row['standard_decoder_opcode'].startswith(('fld ', 'fsd ')))
            for i in range(len(raw)):
                changed = bytearray(self.heap); changed[pc-entry.ENTRY+i] ^= 1
                with patch.object(previous, 'validate'):
                    with self.assertRaisesRegex(ValueError, 'merge ledger'): model.validate(bytes(changed))
        w = int.from_bytes(model.LEDGER[0x200001dc], 'little')
        imm = (((w >> 12) & 1) << 11 | ((w >> 11) & 1) << 4 | ((w >> 9) & 3) << 8 | ((w >> 8) & 1) << 10 | ((w >> 7) & 1) << 6 | ((w >> 6) & 1) << 7 | ((w >> 3) & 7) << 1 | ((w >> 2) & 1) << 5)
        self.assertEqual(0x200001dc + ((imm ^ 0x800) - 0x800), model.STOP)

    def test_each_access_fault_commits_only_prior_instructions(self):
        for target in (0x200001c4, 0x200001c6, 0x200001c8, 0x200001ce, 0x200001d0, 0x200001d2, 0x200001d6):
            for kind in (('exception', 'short', 'long') if target in (0x200001c4, 0x200001c6, 0x200001c8, 0x200001d2) else ('exception',)):
                with self.subTest(pc=hex(target), kind=kind):
                    s, m = self.make(); s.pc = model.START
                    s.regs[15], s.regs[14], s.regs[12] = 0x1000, 0x1008, 0x2000319c
                    read, write = m.read, m.write
                    regs, data = s.regs.copy(), m.data.copy()
                    pcs = [0x200001c4, 0x200001c6, 0x200001c8, 0x200001ca, 0x200001cc, 0x200001ce, 0x200001d0, 0x200001d2, 0x200001d4, 0x200001d6]
                    accesses = [('read', 0x1004, 2), ('read', 0x100c, 2), ('read', 0x1008, 4), ('write', 0x1004, b'\x0a\0'), ('write', 0x1000, bytes.fromhex('44332211')), ('read', fixture.ACCOUNT, 2), ('write', fixture.ACCOUNT, b'\x0a\0')]
                    table = {
                        0x200001c4: (0, {}, {}, 1),
                        0x200001c6: (1, {13: 0xffff}, {}, 2),
                        0x200001c8: (2, {13: 0xffff, 11: 3}, {}, 3),
                        0x200001ce: (5, {13: 0x1000a, 11: 3, 14: 0x11223344}, {}, 4),
                        0x200001d0: (6, {13: 0x1000a, 11: 3, 14: 0x11223344}, {0x1004: 10, 0x1005: 0}, 5),
                        0x200001d2: (7, {13: 0x1000a, 11: 3, 14: 0x11223344}, {0x1004: 10, 0x1005: 0, 0x1000: 0x44, 0x1001: 0x33, 0x1002: 0x22, 0x1003: 0x11}, 6),
                        0x200001d6: (9, {13: 0x1000a, 11: 3, 14: 0x11223344, 15: 10}, {0x1004: 10, 0x1005: 0, 0x1000: 0x44, 0x1001: 0x33, 0x1002: 0x22, 0x1003: 0x11}, 7),
                    }
                    count, changes, writes, event_count = table[target]
                    for reg, value in changes.items(): regs[reg] = value
                    data.update(writes)
                    def injected_read(addr, size):
                        if s.pc == target:
                            if kind == 'exception':
                                m.events.append(('read', addr, size)); raise ValueError('injected')
                            value = read(addr, size)
                            return value[:-1] if kind == 'short' else value + b'\0'
                        return read(addr, size)
                    def injected_write(addr, value):
                        if s.pc == target:
                            m.events.append(('write', addr, value)); raise ValueError('injected')
                        return write(addr, value)
                    m.read, m.write = injected_read, injected_write
                    with patch.object(previous.Machine, 'run', return_value=s):
                        with self.assertRaises(ValueError): s.run(self.heap)
                    self.assertEqual((s.regs, m.data, s.trace, m.events, s.pc),
                                     (regs, data, pcs[:count], accesses[:event_count], target))

    def test_overlapping_store_then_load_and_prefetch_mutant(self):
        for mutant in (False, True):
            with self.subTest(mutant=mutant):
                s, m = self.make(); s.pc = model.START
                s.regs[15], s.regs[14], s.regs[12] = 0x1000, 0x1008, 0x0ffe
                regs, data = s.regs.copy(), m.data.copy()
                read = m.read
                def injected(addr, size):
                    result = read(addr, size)
                    return b'\xff\xff' if mutant and s.pc == 0x200001d2 else result
                m.read = injected
                regs[11], regs[13], regs[14], regs[15] = 3, 0x1000a, 0x11223344, 0x40024000
                data.update({0x1000: 0x44, 0x1001: 0x33, 0x1002: 0x22, 0x1003: 0x11, 0x1004: 18, 0x1005: 0})
                events = [('read', 0x1004, 2), ('read', 0x100c, 2), ('read', 0x1008, 4), ('write', 0x1004, b'\x0a\0'), ('write', 0x1000, bytes.fromhex('44332211')), ('read', 0x1004, 2), ('write', 0x1004, b'\x12\0')]
                with patch.object(previous.Machine, 'run', return_value=s): s.run(self.heap)
                actual = (s.regs, m.data, s.trace, m.events, s.pc)
                expected = (regs, data, list(model.LEDGER), events, model.STOP)
                if mutant:
                    with self.assertRaises(AssertionError): self.assertEqual(actual, expected)
                    self.assertEqual(bytes(m.data[x] for x in (0x1004, 0x1005)), b'\x07\0')
                else:
                    self.assertEqual(actual, expected)

    def test_accounting_overflow_fault_and_success(self):
        for fault in (False, True):
            s, m = self.make(); s.pc = model.START
            s.regs[15], s.regs[14], s.regs[12] = 0x1000, 0x1008, 0x2000319c
            m.data[fixture.ACCOUNT] = m.data[fixture.ACCOUNT + 1] = 0xff
            regs, data = s.regs.copy(), m.data.copy()
            regs[11], regs[13], regs[14] = 3, 0x1000a, 0x11223344
            regs[15] = 0x10007 if fault else 0x40024000
            data.update({0x1004: 10, 0x1005: 0, 0x1000: 0x44, 0x1001: 0x33, 0x1002: 0x22, 0x1003: 0x11})
            events = [('read', 0x1004, 2), ('read', 0x100c, 2), ('read', 0x1008, 4), ('write', 0x1004, b'\x0a\0'), ('write', 0x1000, bytes.fromhex('44332211')), ('read', fixture.ACCOUNT, 2), ('write', fixture.ACCOUNT, b'\x07\0')]
            write = m.write
            if fault:
                def fail(addr, value):
                    if addr == fixture.ACCOUNT:
                        m.events.append(('write', addr, value)); raise ValueError('fault')
                    write(addr, value)
                m.write = fail
            else:
                data.update({fixture.ACCOUNT: 7, fixture.ACCOUNT + 1: 0})
            with patch.object(previous.Machine, 'run', return_value=s):
                if fault:
                    with self.assertRaises(ValueError): s.run(self.heap)
                else: s.run(self.heap)
            trace = list(model.LEDGER)[:9] if fault else list(model.LEDGER)
            self.assertEqual((s.regs, m.data, s.trace, m.events, s.pc), (regs, data, trace, events, 0x200001d6 if fault else model.STOP))

    def test_earlier_branch_same_destination_does_not_continue(self):
        old, m = fixture.Tests().make(alias=False)
        m.map(0x1008, bytes.fromhex('4433221103000000'))
        before = m.data.copy()
        expected = fixture.Tests().expected(before, alias=False)
        s = model.Machine(old.regs, m).run(self.heap)
        self.assertEqual((s.regs, m.data, s.trace, m.events, s.pc), expected)
        self.assertEqual(s.pc, 0x200001d8)
        self.assertNotIn(0x200001c0, s.trace)
        self.assertNotIn(0x200001d8, s.trace)

    def test_partial_backend_write_is_not_rolled_back(self):
        s, m = self.make(); s.pc = model.START
        s.regs[15], s.regs[14], s.regs[12] = 0x1000, 0x1008, 0x2000319c
        regs, data = s.regs.copy(), m.data.copy()
        regs[11], regs[13], regs[14] = 3, 0x1000a, 0x11223344
        data[0x1004] = 10  # backend committed just the first byte
        write = m.write
        def partial(addr, value):
            if addr == 0x1004:
                m.events.append(('write', addr, value)); m.data[addr] = value[0]
                raise ValueError('partial')
            write(addr, value)
        m.write = partial
        with patch.object(previous.Machine, 'run', return_value=s):
            with self.assertRaisesRegex(ValueError, 'partial'): s.run(self.heap)
        self.assertEqual((s.regs, m.data, s.trace, m.events, s.pc),
            (regs, data, [0x200001c4, 0x200001c6, 0x200001c8, 0x200001ca, 0x200001cc],
             [('read', 0x1004, 2), ('read', 0x100c, 2), ('read', 0x1008, 4), ('write', 0x1004, b'\x0a\0')], 0x200001ce))

    def test_isolated_memory_alias_and_fault(self):
        for fault in (False, True):
            s, m = self.make(); s.pc = model.START
            s.regs[15] = s.regs[14] = 0x1008
            s.regs[12] = 0x1008
            before = m.data.copy(); regs = s.regs.copy()
            if fault:
                del m.data[0x100b]; del before[0x100b]
            with patch.object(previous.Machine, 'run', return_value=s):
                if fault:
                    with self.assertRaises(ValueError): s.run(self.heap)
                    regs[13] = regs[11] = 3
                    self.assertEqual((s.regs, m.data, s.trace, s.pc), (regs, before, [0x200001c4, 0x200001c6], 0x200001c8))
                else:
                    s.run(self.heap)
                    regs[13], regs[11], regs[14], regs[15] = 14, 3, 0x11223344, 0x40024000
                    before.update({0x100c: 14, 0x100d: 0, 0x100e: 8, 0x100f: 0})
                    self.assertEqual((s.regs, m.data, s.trace, s.pc), (regs, before, list(model.LEDGER), model.STOP))


if __name__ == '__main__': unittest.main()
