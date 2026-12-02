import json
import unittest
from hashlib import sha256
from unittest.mock import patch

import heap_release_equal_tail as model
import heap_release_head_step as head
import heap_release_entry as entry
import heap_release_counter_step as counter
import reference_40068 as ref
import test_heap_release_loop_step as fixture
from test_heap_release_loop_step import PREFIX_TRACE, PREFIX_EVENTS, expected_regs, after_port_write

JOIN_TRACE = [0x2000016c, 0x20000170, 0x20000174, 0x20000176, 0x20000178, 0x2000017c, 0x20000180, 0x20000182, 0x20000184, 0x20000186, 0x20000188]
LOOP_TRACE = [0x20000140, 0x20000144, 0x20000148, 0x2000014c, 0x20000150, 0x20000154, 0x20000156, 0x20000158, 0x2000015a]
COUNTER_TRACE = [0x2000015e, 0x20000162, 0x20000166, 0x20000168]
ACCOUNT = 0x200031a2
EVIDENCE_HASH = '489de7424e4e91bce566da040e8b9bfa101cb14d8806c4de0a72c79956d95f4d'


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = ref.CARRIER.read_bytes()
        cls.heap = entry.checked_heap(cls.raw)

    def setup_state(self, limit=0x1008, flag=0):
        old, mem = fixture.Tests().setup_state(0x1000, limit, 0x1008, 0x1008)
        mem.map(0x1004, b'\xff\xff'); mem.map(0x1006, flag.to_bytes(2, 'little'))
        mem.map(ACCOUNT, b'\x02\0'); mem.map(counter.COUNTER, b'\xff')
        return model.Machine(old.regs, mem), mem

    def test_identity_and_decoding(self):
        self.assertEqual(sha256(self.raw).hexdigest(), '133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22')
        self.assertEqual(sha256(self.heap).hexdigest(), 'a510cc84e9173549d7f5b68da894f5b5ba9109bcd0c2601653bbdf0f5c964c50')
        raw = (ref.ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), EVIDENCE_HASH)
        ops = json.loads(raw)['selected_functions'][1]['operations']
        for pc, encoding, source, expected in [(0x200001d8, 'b7470240', 0x40448, ('lui', 15, 0x40024000)), (0x200001dc, '99b7', 0x4044c, ('j', 0x20000122))]:
            row = next(x for x in ops if x['addr'] == pc)
            self.assertEqual((row['bytes'], row['size'], row['source_flash_PC']), (encoding, len(bytes.fromhex(encoding)), source))
            self.assertEqual(model.decode(pc, bytes.fromhex(encoding)), expected)
        for i in range(len(self.heap)):
            changed = bytearray(self.heap); changed[i] ^= 1; changed = bytes(changed)
            with patch.object(entry, 'DIGEST', sha256(changed).hexdigest()):
                with self.assertRaises(ValueError): model.validate(changed)

    def test_tail_ledger_and_semantic_mutations_isolated(self):
        # Isolate the new validator from the predecessor's complete identity check.
        with patch.object(head, 'validate'):
            for pc, length in ((0x200001d8, 4), (0x200001dc, 2)):
                for i in range(length):
                    with self.subTest(pc=pc, byte=i):
                        changed = bytearray(self.heap)
                        changed[pc - entry.ENTRY + i] ^= 1
                        with self.assertRaisesRegex(ValueError, '^equal tail ledger$'):
                            model.validate(bytes(changed))
            # Admit valid alternative encodings to the byte ledger; the independent
            # expected operation must still reject changed LUI and jump target.
            for pc, replacement in ((0x200001d8, bytes.fromhex('b7470340')),
                                    (0x200001dc, bytes.fromhex('9db7'))):
                with self.subTest(semantic_pc=pc):
                    changed = bytearray(self.heap)
                    off = pc - entry.ENTRY
                    changed[off:off + len(replacement)] = replacement
                    ledger = dict(model.LEDGER); ledger[pc] = replacement
                    with patch.object(model, 'LEDGER', ledger):
                        with self.assertRaisesRegex(ValueError, '^equal tail decode$'):
                            model.validate(bytes(changed))

    def test_range_branch_reaches_tail_from_entry(self):
        old, m = fixture.Tests().setup_state(0x1000, 0x2000, 0x1007, 0x1008)
        before = m.data.copy()
        s = model.Machine(old.regs, m).run(self.heap)
        regs = expected_regs(0x1000, 0x2000, 0x1007)
        regs[17], regs[14], regs[15] = 0x1008, 0x1008, 0x40024000
        self.assertEqual(s.regs, regs)
        self.assertEqual(s.pc, 0x20000122)
        self.assertEqual(s.trace, PREFIX_TRACE + [0x20000140, 0x20000144, 0x20000148, 0x2000014c, 0x20000150, 0x200001d8, 0x200001dc])
        self.assertEqual(m.events, PREFIX_EVENTS + [('read', 0x1000, 4)])
        self.assertEqual(m.data, after_port_write(before))

    def test_entry_complete_equal_and_unequal(self):
        for limit in (0x1008, 0xffffffff):
            for flag in (0, 0x8001):
                with self.subTest(limit=limit, flag=flag):
                    s, m = self.setup_state(limit, flag); before = m.data.copy(); s.run(self.heap)
                    regs = expected_regs(0x1000, limit, 0x1008)
                    regs[17], regs[10], regs[11], regs[12], regs[14] = 0x1008, 0x2000319c, 0xffff, 0x2000319c, 0x1008
                    if limit == 0x1008: regs[15] = 0x40024000
                    self.assertEqual(s.regs, regs)
                    self.assertEqual(s.pc, 0x20000122 if limit == 0x1008 else 0x200001b4)
                    trace = PREFIX_TRACE + LOOP_TRACE + (COUNTER_TRACE if flag else []) + JOIN_TRACE + [0x200001ae, 0x200001b0]
                    if limit == 0x1008: trace += [0x200001d8, 0x200001dc]
                    self.assertEqual(s.trace, trace)
                    events = PREFIX_EVENTS + [('read', 0x1000, 4), ('read', 0x1006, 2)]
                    if flag: events += [('read', counter.COUNTER, 1), ('write', counter.COUNTER, b'\0')]
                    events += [('read', 0x1004, 2), ('read', ACCOUNT, 2), ('write', 0x1006, b'\0\0'), ('write', ACCOUNT, b'\x01\0'), ('read', 0x1000, 4)]
                    self.assertEqual(m.events, events)
                    expected = after_port_write(before)
                    if flag: expected[counter.COUNTER] = 0
                    expected.update({0x1006: 0, 0x1007: 0, ACCOUNT: 1, ACCOUNT+1: 0})
                    self.assertEqual(m.data, expected)

    def test_entry_alias_uses_post_join_word(self):
        address = 0x200031a0
        for sentinel in (0x20010000, 0x20040000):
            with self.subTest(sentinel=sentinel):
                old, m = fixture.Tests().setup_state(address, sentinel, address + 8, 0x20010000)
                m.map(address + 4, b'\x03\0'); m.map(address + 6, b'\0\0')
                before = m.data.copy(); s = model.Machine(old.regs, m).run(self.heap)
                regs = expected_regs(address, sentinel, address + 8)
                regs[17], regs[10], regs[11], regs[12], regs[14] = 0x20010000, 0x2000319c, 3, 0x2000319c, 0x20040000
                if sentinel == 0x20040000: regs[15] = 0x40024000
                self.assertEqual(s.regs, regs)
                self.assertEqual(s.pc, 0x20000122 if sentinel == 0x20040000 else 0x200001b4)
                self.assertEqual(s.trace, PREFIX_TRACE + LOOP_TRACE + JOIN_TRACE + [0x200001ae, 0x200001b0] + ([0x200001d8, 0x200001dc] if sentinel == 0x20040000 else []))
                self.assertEqual(m.events, PREFIX_EVENTS + [('read', address, 4), ('read', address+6, 2), ('read', address+4, 2), ('read', ACCOUNT, 2), ('write', address+6, b'\0\0'), ('write', ACCOUNT, b'\x04\x20'), ('read', address, 4)])
                expected = after_port_write(before); expected.update({address+6: 0, address+7: 0, ACCOUNT: 4, ACCOUNT+1: 0x20})
                self.assertEqual(m.data, expected)

    def test_isolated_tail_no_memory_access_even_with_alias_or_fault_backend(self):
        s, m = self.setup_state(); s.pc = model.START; s.regs[15] = ACCOUNT
        before, regs = m.data.copy(), s.regs.copy()
        def fault(*args): raise ValueError('unexpected memory access')
        m.read = m.write = fault
        with patch.object(head.Machine, 'run', return_value=s): s.run(self.heap)
        regs[15] = 0x40024000
        self.assertEqual((s.pc, s.trace, s.regs, m.events, m.data), (0x20000122, [0x200001d8, 0x200001dc], regs, [], before))

    def test_entry_second_read_fault_preserves_prior_state(self):
        s, m = self.setup_state(); before = m.data.copy(); read = m.read; calls = []
        def injected(addr, size):
            if (addr, size) == (0x1000, 4):
                calls.append(1)
                if len(calls) == 2:
                    m.events.append(('read', addr, size)); raise ValueError('fault')
            return read(addr, size)
        m.read = injected
        with self.assertRaisesRegex(ValueError, 'fault'): s.run(self.heap)
        regs = expected_regs(0x1000, 0x1008, 0x1008)
        regs[17], regs[10], regs[11], regs[12], regs[14] = 0x1008, 0x2000319c, 0xffff, 0x2000319c, 1
        self.assertEqual(s.regs, regs)
        self.assertEqual(s.pc, 0x200001ae)
        self.assertEqual(s.trace, PREFIX_TRACE + LOOP_TRACE + JOIN_TRACE)
        self.assertEqual(m.events, PREFIX_EVENTS + [('read', 0x1000, 4), ('read', 0x1006, 2), ('read', 0x1004, 2), ('read', ACCOUNT, 2), ('write', 0x1006, b'\0\0'), ('write', ACCOUNT, b'\x01\0'), ('read', 0x1000, 4)])
        expected = after_port_write(before); expected.update({0x1006: 0, 0x1007: 0, ACCOUNT: 1, ACCOUNT+1: 0})
        self.assertEqual(m.data, expected)


if __name__ == '__main__': unittest.main()
