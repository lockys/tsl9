import json
import unittest
from hashlib import sha256
from unittest.mock import patch

import heap_release_head_step as model
import heap_release_join_step as join
import heap_release_counter_step as counter
import heap_release_entry as entry
import reference_40068 as ref
from test_heap_release_loop_step import PREFIX_TRACE, PREFIX_EVENTS, expected_regs, after_port_write
import test_heap_release_loop_step as loop_fixture

TAIL = [0x20000140, 0x20000144, 0x20000148, 0x2000014c, 0x20000150, 0x20000154, 0x20000156, 0x20000158, 0x2000015a]
JOIN = [0x2000016c, 0x20000170, 0x20000174, 0x20000176, 0x20000178, 0x2000017c, 0x20000180, 0x20000182, 0x20000184, 0x20000186, 0x20000188]
HEAD = [0x200001ae, 0x200001b0]
ACCOUNT = 0x200031a2


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def setup(self, limit=0xffffffff, flag=0):
        old, mem = loop_fixture.Tests().setup_state(0x1000, limit, 0x1008, 0x1008)
        mem.map(0x1004, b'\xff\xff'); mem.map(0x1006, flag.to_bytes(2, 'little'))
        mem.map(ACCOUNT, b'\x02\x00'); mem.map(counter.COUNTER, b'\xff')
        return model.Machine(old.regs, mem), mem

    def test_evidence_identity(self):
        ops = json.loads((ref.ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_text(encoding='utf-8'))['selected_functions'][1]['operations']
        self.assertEqual(b''.join(bytes.fromhex(x['bytes']) for x in ops), model.IDENTITY)
        for pc, raw, expected in ((0x200001ae, '9843', ('lw', 14, 15, 0)), (0x200001b0, '63046702', ('beq', 14, 6, 0x200001d8))):
            row = next(x for x in ops if x['addr'] == pc)
            self.assertEqual((row['bytes'], row['source_flash_PC']), (raw, 0x40380 + pc - entry.ENTRY))
            self.assertEqual(model.decode(pc, bytes.fromhex(raw)), expected)
        for i in range(len(self.heap)):
            changed = bytearray(self.heap); changed[i] ^= 1; changed = bytes(changed)
            with patch.object(entry, 'DIGEST', sha256(changed).hexdigest()):
                with self.assertRaises(ValueError): model.validate(changed)

    def test_entry_both_directions_complete_state(self):
        for limit in (0x1008, 0xffffffff):
            for flag in (0, 0x8001):
                with self.subTest(limit=limit, flag=flag):
                    s, m = self.setup(limit, flag); before = m.data.copy(); s.run(self.heap)
                    regs = expected_regs(0x1000, limit, 0x1008)
                    regs[17], regs[10], regs[11], regs[12], regs[14] = 0x1008, 0x2000319c, 0xffff, 0x2000319c, 0x1008
                    self.assertEqual(s.regs, regs)
                    self.assertEqual(s.pc, 0x200001d8 if limit == 0x1008 else 0x200001b4)
                    self.assertEqual(s.trace, PREFIX_TRACE + TAIL + (list(counter.LEDGER) if flag == 0x8001 else []) + JOIN + HEAD)
                    events = PREFIX_EVENTS + [('read', 0x1000, 4), ('read', 0x1006, 2)]
                    if flag == 0x8001: events += [('read', counter.COUNTER, 1), ('write', counter.COUNTER, b'\0')]
                    events += [('read', 0x1004, 2), ('read', ACCOUNT, 2), ('write', 0x1006, b'\0\0'), ('write', ACCOUNT, b'\x01\0'), ('read', 0x1000, 4)]
                    self.assertEqual(m.events, events)
                    expected = after_port_write(before)
                    if flag == 0x8001: expected[counter.COUNTER] = 0
                    expected.update({0x1006: 0, 0x1007: 0, ACCOUNT: 1, ACCOUNT+1: 0})
                    self.assertEqual(m.data, expected)

    def test_fault_and_alias_synthetic(self):
        for kind in ('unaligned', 'exception', 'short', 'long', 'alias'):
            with self.subTest(kind=kind):
                s, m = self.setup(); s.pc = model.START
                s.regs[15] = 0x1001 if kind == 'unaligned' else 0x1000
                if kind == 'alias': s.regs[15] = ACCOUNT - 2
                before = m.data.copy(); regs = s.regs.copy(); read = m.read
                if kind != 'unaligned':
                    def bad(addr, n):
                        if kind == 'exception':
                            m.events.append(('read', addr, n)); raise ValueError('fault')
                        data = read(addr, n)
                        if kind == 'short': return data[:3]
                        if kind == 'long': return data + b'\0'
                        return data
                    m.read = bad
                if kind == 'alias':
                    # The four-byte load overlaps the accounting halfword.
                    m.map(ACCOUNT - 2, b'\x34\x12'); before = m.data.copy()
                    regs[14] = 0x00021234
                    with patch.object(join.Machine, 'run', return_value=s): s.run(self.heap)
                    self.assertEqual(s.pc, 0x200001b4); self.assertEqual(s.trace, HEAD)
                    self.assertEqual(m.events, [('read', ACCOUNT-2, 4)])
                else:
                    with patch.object(join.Machine, 'run', return_value=s):
                        with self.assertRaises(ValueError): s.run(self.heap)
                    self.assertEqual(s.pc, model.START); self.assertEqual(s.trace, [])
                    self.assertEqual(m.events, [] if kind == 'unaligned' else [('read', 0x1000, 4)])
                self.assertEqual(s.regs, regs); self.assertEqual(m.data, before)

    def test_real_entry_alias_changes_later_load(self):
        head = 0x200031a0
        for sentinel in (0x20010000, 0x20040000):
            with self.subTest(sentinel=hex(sentinel)):
                old, m = loop_fixture.Tests().setup_state(head, sentinel, head + 8, 0x20010000)
                m.map(head + 4, b'\x03\0'); m.map(head + 6, b'\0\0')
                before = m.data.copy()
                s = model.Machine(old.regs, m).run(self.heap)
                regs = expected_regs(head, sentinel, head + 8)
                regs[17], regs[10], regs[11], regs[12], regs[14] = 0x20010000, 0x2000319c, 3, 0x2000319c, 0x20040000
                self.assertEqual(s.regs, regs)
                self.assertEqual(s.pc, 0x200001d8 if sentinel == 0x20040000 else 0x200001b4)
                self.assertNotEqual(s.pc, 0x200001d8 if sentinel == 0x20010000 else 0x200001b4)
                self.assertEqual(s.trace, PREFIX_TRACE + TAIL + JOIN + HEAD)
                self.assertEqual(m.events, PREFIX_EVENTS + [('read', head, 4), ('read', head+6, 2), ('read', head+4, 2), ('read', ACCOUNT, 2), ('write', head+6, b'\0\0'), ('write', ACCOUNT, b'\x04\x20'), ('read', head, 4)])
                expected = after_port_write(before)
                expected.update({head+6: 0, head+7: 0, ACCOUNT: 4, ACCOUNT+1: 0x20})
                self.assertEqual(m.data, expected)

    def test_first_head_read_wrong_width_rejected_by_wrapper_from_entry(self):
        for kind in ('short', 'long'):
            with self.subTest(kind=kind):
                s, m = self.setup(); before = m.data.copy(); read = m.read
                def injected(addr, size):
                    data = read(addr, size)
                    if addr == 0x1000 and size == 4:
                        return data[:3] if kind == 'short' else data + b'\x01'
                    return data
                m.read = injected
                with self.assertRaisesRegex(ValueError, 'memory read width'):
                    s.run(self.heap)
                self.assertEqual(s.pc, 0x20000140)
                self.assertEqual(s.regs, expected_regs(0x1000, 0xffffffff, 0x1008))
                self.assertEqual(s.trace, PREFIX_TRACE)
                self.assertEqual(m.events, PREFIX_EVENTS + [('read', 0x1000, 4)])
                self.assertEqual(m.data, after_port_write(before))

    def test_first_head_read_unchecked_if_wrapper_bypassed(self):
        for kind in ('short', 'long'):
            with self.subTest(kind=kind):
                s, m = self.setup(); before = m.data.copy(); read = m.read; calls = []
                def injected(addr, size):
                    data = read(addr, size)
                    if addr == 0x1000 and size == 4:
                        calls.append(addr)
                        if len(calls) == 1:
                            return data[:3] if kind == 'short' else data + b'\x01'
                    return data
                m.read = injected
                # Deliberate nonstandard configuration: bypass CheckedMemory.
                s.memory = m
                s.run(self.heap)
                regs = expected_regs(0x1000, 0xffffffff, 0x1008)
                regs[17], regs[10], regs[11], regs[12], regs[14] = (0x1008 if kind == 'short' else 0x100001008), 0x2000319c, 0xffff, 0x2000319c, 0x1008
                self.assertEqual(s.regs, regs)
                self.assertEqual(s.pc, 0x200001b4)
                self.assertEqual(s.trace, PREFIX_TRACE + TAIL + JOIN + HEAD)
                self.assertEqual(m.events, PREFIX_EVENTS + [('read', 0x1000, 4), ('read', 0x1006, 2), ('read', 0x1004, 2), ('read', ACCOUNT, 2), ('write', 0x1006, b'\0\0'), ('write', ACCOUNT, b'\x01\0'), ('read', 0x1000, 4)])
                expected = after_port_write(before)
                expected.update({0x1006: 0, 0x1007: 0, ACCOUNT: 1, ACCOUNT+1: 0})
                self.assertEqual(m.data, expected)
                self.assertEqual(len(calls), 2)

    def test_second_head_read_fault_from_entry(self):
        for kind in ('exception', 'short', 'long'):
            with self.subTest(kind=kind):
                s, m = self.setup(); before = m.data.copy(); read = m.read; calls = []
                def injected(addr, size):
                    if addr == 0x1000 and size == 4:
                        calls.append(addr)
                        if len(calls) == 2 and kind == 'exception':
                            m.events.append(('read', addr, size))
                            raise ValueError('injected read fault')
                    data = read(addr, size)
                    if addr == 0x1000 and size == 4 and len(calls) == 2:
                        return data[:3] if kind == 'short' else data + b'\x01'
                    return data
                m.read = injected
                with self.assertRaisesRegex(ValueError, 'injected read fault' if kind == 'exception' else 'memory read width'):
                    s.run(self.heap)
                regs = expected_regs(0x1000, 0xffffffff, 0x1008)
                regs[17], regs[10], regs[11], regs[12], regs[14] = 0x1008, 0x2000319c, 0xffff, 0x2000319c, 1
                self.assertEqual(s.regs, regs)
                self.assertEqual(s.pc, 0x200001ae)
                self.assertEqual(s.trace, PREFIX_TRACE + TAIL + JOIN)
                self.assertEqual(m.events, PREFIX_EVENTS + [('read', 0x1000, 4), ('read', 0x1006, 2), ('read', 0x1004, 2), ('read', ACCOUNT, 2), ('write', 0x1006, b'\0\0'), ('write', ACCOUNT, b'\x01\0'), ('read', 0x1000, 4)])
                expected = after_port_write(before)
                expected.update({0x1006: 0, 0x1007: 0, ACCOUNT: 1, ACCOUNT+1: 0})
                self.assertEqual(m.data, expected)
                self.assertEqual(len(calls), 2)

    def test_earlier_boundary(self):
        old, m = loop_fixture.Tests().setup_state(0x1000, 0x1000, 1, 0x1008)
        s = model.Machine(old.regs, m).run(self.heap)
        self.assertNotIn(model.START, s.trace)
        self.assertEqual(s.pc, 0x20000126)


if __name__ == '__main__': unittest.main()
