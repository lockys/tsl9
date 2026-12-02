import json
import unittest
from hashlib import sha256
from unittest.mock import patch

import heap_release_join_step as model
import heap_release_counter_step as counter
import heap_release_entry as entry
import reference_40068 as ref
import test_heap_release_counter_step as fixture
from test_heap_release_loop_step import PREFIX_TRACE, PREFIX_EVENTS, expected_regs, after_port_write


EXPECTED_OPS = {
    0x2000016c: ('lui', 12, 0x20003000),
    0x20000170: ('addi', 10, 12, 412),
    0x20000174: ('lhu', 11, 15, 4),
    0x20000176: ('lhu', 14, 10, 6),
    0x20000178: ('sh', 0, 15, 6),
    0x2000017c: ('addi', 12, 12, 412),
    0x20000180: ('add', 14, 14, 11),
    0x20000182: ('slli', 14, 14, 16),
    0x20000184: ('srli', 14, 14, 16),
    0x20000186: ('sh', 14, 10, 6),
    0x20000188: ('beq', 15, 28, 0x200001ae),
}
JOIN_PCS = list(EXPECTED_OPS)
TAIL = [0x20000140, 0x20000144, 0x20000148, 0x2000014c, 0x20000150, 0x20000154, 0x20000156, 0x20000158, 0x2000015a]
ACCOUNT = 0x200031a2


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def setup(self, flag=0x8001, count=255):
        old, m = fixture.Tests().setup(flag, count)
        m.map(0x1004, b'\xff\xff')
        m.map(0x200031a2, b'\x02\x00')
        return model.Machine(old.regs, m), m

    def test_ledger(self):
        ops = json.loads((ref.ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_text(encoding='utf-8'))['selected_functions'][1]['operations']
        self.assertEqual(b''.join(bytes.fromhex(x['bytes']) for x in ops), model.IDENTITY)
        for pc, data in model.LEDGER.items():
            op = next(x for x in ops if x['addr'] == pc)
            self.assertEqual((bytes.fromhex(op['bytes']), op['source_flash_PC']), (data, 0x40380 + pc - entry.ENTRY))
            self.assertEqual(model.decode(pc, data), EXPECTED_OPS[pc])
        for i in range(len(self.heap)):
            changed = bytearray(self.heap); changed[i] ^= 1; changed = bytes(changed)
            with patch.object(entry, 'DIGEST', sha256(changed).hexdigest()):
                with self.assertRaises(ValueError): model.validate(changed)

    def test_ops_and_control_flow_mutations_detected(self):
        for pc, expected in EXPECTED_OPS.items():
            changed = list(expected); changed[-1] ^= 2
            with patch.dict(model.OPS, {pc: tuple(changed)}):
                with self.assertRaises(AssertionError):
                    self.assertEqual(model.decode(pc, model.LEDGER[pc]), expected)
        # Execute a branch-target mutation: the independent destination check must fail.
        s, m = self.setup(0)
        with patch.dict(model.OPS, {0x20000188: ('beq', 15, 28, 0x200001b0)}):
            s.run(self.heap)
            with self.assertRaises(AssertionError): self.assertEqual(s.pc, 0x200001ae)

    def test_entry_flags_and_complete_state(self):
        tail = [0x20000140, 0x20000144, 0x20000148, 0x2000014c, 0x20000150, 0x20000154, 0x20000156, 0x20000158, 0x2000015a]
        for flag in (0, 0x8001, 0xffff):
            s, m = self.setup(flag); before = m.data.copy(); s.run(self.heap)
            regs = expected_regs(0x1000, 0xffffffff, 0x1008)
            regs[17], regs[10], regs[11], regs[12], regs[14] = 0x1008, 0x2000319c, 0xffff, 0x2000319c, 1
            self.assertEqual(s.regs, regs)
            self.assertEqual(s.pc, model.TAKEN)
            self.assertEqual(s.trace, PREFIX_TRACE + tail + (list(counter.LEDGER) if flag == 0x8001 else []) + list(model.LEDGER))
            events = PREFIX_EVENTS + [('read', 0x1000, 4), ('read', 0x1006, 2)]
            if flag == 0x8001: events += [('read', counter.COUNTER, 1), ('write', counter.COUNTER, b'\0')]
            events += [('read', 0x1004, 2), ('read', 0x200031a2, 2), ('write', 0x1006, b'\0\0'), ('write', 0x200031a2, b'\x01\0')]
            self.assertEqual(m.events, events)
            expected = after_port_write(before)
            if flag == 0x8001: expected[counter.COUNTER] = 0
            expected.update({0x1006: 0, 0x1007: 0, 0x200031a2: 1, 0x200031a3: 0})
            self.assertEqual(m.data, expected)

    def test_other_branch_isolated(self):
        s, m = self.setup(0)
        s.regs[15], s.regs[28], s.pc = 0x1000, 0x2000, model.START
        with patch.object(counter.Machine, 'run', return_value=s): s.run(self.heap)
        self.assertEqual(s.pc, model.FALLTHROUGH)
        self.assertEqual(s.trace, list(model.LEDGER))

    def test_alias_order(self):
        s, m = self.setup(0)
        read, write = m.read, m.write
        def alias_read(a, n):
            if a == 0x200031a2:
                m.events.append(('read', a, n)); return bytes(m.data[0x1006+i] for i in range(n))
            return read(a, n)
        def alias_write(a, data):
            if a == 0x200031a2:
                m.events.append(('write', a, data))
                for i, b in enumerate(data): m.data[0x1006+i] = b
                return
            return write(a, data)
        m.read, m.write = alias_read, alias_write
        s.run(self.heap)
        self.assertEqual(m.events[-4:], [('read', 0x1004, 2), ('read', 0x200031a2, 2), ('write', 0x1006, b'\0\0'), ('write', 0x200031a2, b'\xff\xff')])
        self.assertEqual((m.data[0x1006], m.data[0x1007]), (255, 255))

    def test_faults(self):
        cases = [(0x1004, 0x20000174, 'read'), (ACCOUNT, 0x20000176, 'read'),
                 (0x1006, 0x20000178, 'write'), (ACCOUNT, 0x20000186, 'write')]
        for address, pc, mode in cases:
            for fault in (('short0', 'short1', 'long', 'exception') if mode == 'read' else ('exception', 'partial')):
                with self.subTest(pc=hex(pc), fault=fault):
                    s, m = self.setup(0); before = m.data.copy(); read, write = m.read, m.write
                    def badread(a, n):
                        if a == address and mode == 'read' and fault == 'exception':
                            m.events.append(('read', a, n)); raise ValueError('read fault')
                        data = read(a, n)
                        if a == address and mode == 'read':
                            return {'short0': b'', 'short1': data[:1], 'long': data + b'\0'}[fault]
                        return data
                    def badwrite(a, data):
                        if a == address and mode == 'write':
                            m.events.append(('write', a, bytes(data)))
                            if fault == 'partial': m.data[a] = data[0]
                            raise ValueError('write fault')
                        return write(a, data)
                    m.read, m.write = badread, badwrite
                    with self.assertRaises(ValueError): s.run(self.heap)
                    idx = JOIN_PCS.index(pc)
                    self.assertEqual(s.pc, pc)
                    self.assertEqual(s.trace, PREFIX_TRACE + TAIL + JOIN_PCS[:idx])
                    regs = expected_regs(0x1000, 0xffffffff, 0x1008)
                    regs[17], regs[12], regs[10], regs[14] = 0x1008, 0x20003000, 0x2000319c, 0x8001
                    if pc != 0x20000174: regs[11] = 0xffff
                    if pc in (0x20000178, 0x20000186): regs[14] = 2
                    if pc == 0x20000186: regs[12], regs[14] = 0x2000319c, 1
                    self.assertEqual(s.regs, regs)
                    ev = PREFIX_EVENTS + [('read', 0x1000, 4), ('read', 0x1006, 2)]
                    join_events = [('read', 0x1004, 2), ('read', ACCOUNT, 2), ('write', 0x1006, b'\0\0'), ('write', ACCOUNT, b'\x01\0')]
                    self.assertEqual(m.events, ev + join_events[:cases.index((address, pc, mode))+1])
                    expected = after_port_write(before)
                    if pc == 0x20000186: expected.update({0x1006: 0, 0x1007: 0})
                    if fault == 'partial': expected[address] = 1 if pc == 0x20000186 else 0
                    self.assertEqual(m.data, expected)

    def test_real_address_aliases_from_entry(self):
        from test_heap_release_loop_step import Tests as LoopFixture
        for head in (0x2000319c, 0x20002fa0):
            for flag in (0x8001, 0x1234):
                with self.subTest(head=hex(head), flag=hex(flag)):
                    old, m = LoopFixture().setup_state(head, 0xffffffff, head + 8, head + 8)
                    m.map(head + 4, b'\xff\x12'); m.map(head + 6, flag.to_bytes(2, 'little'))
                    if head != 0x2000319c: m.map(ACCOUNT, b'\x01\x00')
                    if head != 0x20002fa0: m.map(counter.COUNTER, b'\xff')
                    before = m.data.copy()
                    s = model.Machine(old.regs, m).run(self.heap)
                    size = 0x1200 if head == 0x20002fa0 and flag == 0x8001 else 0x12ff
                    acc = flag if head == 0x2000319c else 1
                    result = (size + acc) & 0xffff
                    regs = expected_regs(head, 0xffffffff, head + 8)
                    regs[17], regs[10], regs[11], regs[12], regs[14] = head + 8, 0x2000319c, size, 0x2000319c, result
                    self.assertEqual(s.regs, regs)
                    self.assertEqual(s.pc, 0x200001ae)
                    self.assertEqual(s.trace, PREFIX_TRACE + TAIL + (list(counter.LEDGER) if flag == 0x8001 else []) + JOIN_PCS)
                    events = PREFIX_EVENTS + [('read', head, 4), ('read', head + 6, 2)]
                    if flag == 0x8001: events += [('read', counter.COUNTER, 1), ('write', counter.COUNTER, b'\0')]
                    events += [('read', head + 4, 2), ('read', ACCOUNT, 2), ('write', head + 6, b'\0\0'), ('write', ACCOUNT, result.to_bytes(2, 'little'))]
                    self.assertEqual(m.events, events)
                    expected = after_port_write(before)
                    if flag == 0x8001: expected[counter.COUNTER] = 0
                    expected.update({head + 6: 0, head + 7: 0})
                    expected.update({ACCOUNT: result & 255, ACCOUNT + 1: result >> 8})
                    self.assertEqual(m.data, expected)

    def test_header_size_account_same_address_isolated(self):
        for taken in (False, True):
            s, m = self.setup(0); head = ACCOUNT - 4
            m.data.update({ACCOUNT: 1, ACCOUNT + 1: 0}); m.map(head + 6, b'\x55\xaa')
            s.pc = model.START; s.regs[15] = head; s.regs[28] = head if taken else head + 4
            regs = s.regs.copy(); before = m.data.copy()
            with patch.object(counter.Machine, 'run', return_value=s): s.run(self.heap)
            regs[10], regs[11], regs[12], regs[14] = 0x2000319c, 1, 0x2000319c, 2
            self.assertEqual(s.regs, regs)
            self.assertEqual(s.pc, 0x200001ae if taken else 0x2000018c)
            self.assertEqual(s.trace, JOIN_PCS)
            self.assertEqual(m.events, [('read', ACCOUNT, 2), ('read', ACCOUNT, 2), ('write', head + 6, b'\0\0'), ('write', ACCOUNT, b'\x02\0')])
            before.update({head + 6: 0, head + 7: 0, ACCOUNT: 2, ACCOUNT + 1: 0})
            self.assertEqual(m.data, before)

    def test_no_overflow_and_early_stop(self):
        for size, result in ((0x1234, 0x1235), (0xffff, 0)):
            s, m = self.setup(0); m.data.update({0x1004: size & 255, 0x1005: size >> 8, ACCOUNT: 1, ACCOUNT + 1: 0})
            s.run(self.heap)
            self.assertEqual(s.regs[14], result)
            self.assertEqual(m.events[-1], ('write', ACCOUNT, result.to_bytes(2, 'little')))
        from test_heap_release_loop_step import Tests as LoopFixture
        old, m = LoopFixture().setup_state(0x1000, 0x1000, 1, 0x1008)
        s = model.Machine(old.regs, m).run(self.heap)
        self.assertNotIn(model.START, s.trace)
        self.assertFalse(any(e[1] in (0x1004, ACCOUNT) for e in m.events))

    def test_unaligned_isolated(self):
        s, m = self.setup(0); s.regs[15] = 0x1001; s.regs[28] = 0x1001; s.pc = model.START
        before, regs = m.data.copy(), s.regs.copy()
        regs[12], regs[10] = 0x20003000, 0x2000319c
        with patch.object(counter.Machine, 'run', return_value=s):
            with self.assertRaisesRegex(ValueError, 'unaligned read'): s.run(self.heap)
        self.assertEqual(s.pc, 0x20000174)
        self.assertEqual(s.trace, [0x2000016c, 0x20000170])
        self.assertEqual(s.regs, regs)
        self.assertEqual(m.events, [])
        self.assertEqual(m.data, before)


if __name__ == '__main__': unittest.main()
