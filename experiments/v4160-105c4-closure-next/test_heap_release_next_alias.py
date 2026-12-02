"""Offline entry-chain test with a deliberately artificial backend write alias."""
import unittest
from unittest.mock import patch

import heap_release_entry as entry
import heap_release_next_branch as model
import reference_40068 as ref
import test_heap_release_head_step as fixture
from test_heap_release_loop_step import PREFIX_TRACE, PREFIX_EVENTS, expected_regs, after_port_write

WORD = 0x20003190
ACCOUNT = 0x200031a2


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def make(self, alias=True):
        old, mem = fixture.Tests().setup()
        mem.map(WORD, (0x1008).to_bytes(4, 'little'))
        write = mem.write
        def aliased_write(addr, data):
            write(addr, data)
            if alias and addr == ACCOUNT:
                # Artificial backend side effect, not an additional CPU store.
                mem.data.update({WORD + i: b for i, b in enumerate(data)})
        mem.write = aliased_write
        return model.Machine(old.regs, mem), mem

    def expected(self, before, alias=True):
        regs = expected_regs(0x1000, 0xffffffff, 0x1008)
        regs[17], regs[10], regs[11], regs[12], regs[14] = 0x1008, 0x2000319c, 0xffff, 0x2000319c, 0x1008
        regs[13] = 1 if alias else 0x1008
        data = after_port_write(before)
        data.update({0x1006: 0, 0x1007: 0, ACCOUNT: 1, ACCOUNT+1: 0})
        if alias:
            data.update({WORD: 1, WORD+1: 0})
        trace = PREFIX_TRACE + fixture.TAIL + fixture.JOIN + fixture.HEAD + [0x200001b4, 0x200001b8, 0x200001bc]
        events = PREFIX_EVENTS + [('read', 0x1000, 4), ('read', 0x1006, 2),
            ('read', 0x1004, 2), ('read', ACCOUNT, 2), ('write', 0x1006, b'\0\0'),
            ('write', ACCOUNT, b'\x01\0'), ('read', 0x1000, 4), ('read', WORD, 4)]
        return regs, data, trace, events, 0x200001c0 if alias else 0x200001d8

    def test_entry_alias_changes_word_and_branch(self):
        for alias in (False, True):
            with self.subTest(alias=alias):
                s, m = self.make(alias); before = m.data.copy()
                self.assertEqual(int.from_bytes(bytes(before[WORD+i] for i in range(4)), 'little'), 0x1008)
                s.run(self.heap)
                self.assertEqual((s.regs, m.data, s.trace, m.events, s.pc), self.expected(before, alias))
                self.assertEqual(len(s.regs), 32)
                self.assertEqual(s.regs[14], 0x1008)  # comparison target, unchanged
                self.assertEqual(s.regs[13], 1 if alias else 0x1008)

    def test_final_read_fault_preserves_prior_alias(self):
        for kind in ('exception', 'short', 'long', 'unmapped'):
            with self.subTest(kind=kind):
                s, m = self.make(); before = m.data.copy(); read = m.read
                if kind == 'unmapped':
                    del m.data[WORD+3]; del before[WORD+3]
                def fault(addr, size):
                    if addr == WORD and kind == 'exception':
                        m.events.append(('read', addr, size)); raise ValueError('fault')
                    value = read(addr, size)
                    if addr == WORD and kind == 'short': return value[:-1]
                    if addr == WORD and kind == 'long': return value + b'\0'
                    return value
                m.read = fault
                message = {'exception': '^fault$', 'short': '^memory read width$',
                           'long': '^memory read width$', 'unmapped': '^unmapped read$'}[kind]
                with self.assertRaisesRegex(ValueError, message): s.run(self.heap)
                regs, data, trace, events, _ = self.expected(before)
                regs[13] = 0x20003000
                self.assertEqual((s.regs, m.data, s.trace, m.events, s.pc),
                                 (regs, data, trace[:-2], events, 0x200001b8))

    def test_tamper_detection(self):
        # The complete-state oracle must reject suppressing the alias or forging the final read.
        for kind in ('no_alias', 'forged_read'):
            with self.subTest(kind=kind):
                s, m = self.make(alias=kind != 'no_alias'); before = m.data.copy()
                if kind == 'forged_read':
                    read = m.read
                    def forged(addr, size):
                        value = read(addr, size)
                        return (0x1008).to_bytes(4, 'little') if addr == WORD else value
                    m.read = forged
                s.run(self.heap)
                with self.assertRaises(AssertionError):
                    self.assertEqual((s.regs, m.data, s.trace, m.events, s.pc), self.expected(before))
        changed = bytearray(self.heap); changed[model.LOAD-entry.ENTRY] ^= 1
        with self.assertRaises(ValueError): model.validate(bytes(changed))
        # Also exercise this stage's ledger without relying on the inherited identity check.
        import heap_release_restore_tail as previous
        with patch.object(previous, 'validate'):
            with self.assertRaises(ValueError): model.validate(bytes(changed))


if __name__ == '__main__': unittest.main()
