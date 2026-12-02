import json
import unittest
from hashlib import sha256
from unittest.mock import patch

import heap_release_range_step as model
import heap_release_loop_step as loop
import heap_release_entry as entry
import reference_40068 as ref
from test_heap_release_loop_step import (Tests as LoopTests, PREFIX_TRACE, PREFIX_EVENTS,
                                         expected_regs, after_port_write)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def state(self, head, limit, a0, node):
        fixture = LoopTests()
        old, memory = fixture.setup_state(head, limit, a0, node)
        return model.Machine(old.regs, memory), memory

    def test_ledger_and_decode(self):
        ops = json.loads((ref.ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_text(encoding='utf-8'))['selected_functions'][1]['operations']
        for pc, data in model.LEDGER.items():
            self.assertEqual(next(op['bytes'] for op in ops if op['addr'] == pc), data.hex())
        self.assertEqual(model.decode(model.SECOND, model.LEDGER[model.SECOND]), ('bltu', 17, 10, loop.MOVE_PREV))
        self.assertEqual(model.decode(model.COMPARE, model.LEDGER[model.COMPARE]), ('bltu', 10, 14, model.TAIL))
        model.validate(self.heap)
        with self.assertRaisesRegex(ValueError, 'immutable'):
            model.validate(bytearray(self.heap))
        for pc, data in model.LEDGER.items():
            for i in range(len(data)):
                changed = bytearray(self.heap); changed[pc-entry.ENTRY+i] ^= 1; changed = bytes(changed)
                with patch.object(entry, 'DIGEST', sha256(changed).hexdigest()):
                    with self.assertRaisesRegex(ValueError, 'ledger'):
                        model.validate(changed)

    def test_actual_chain_paths(self):
        # second less/equal/greater, third less/equal, RV32 wrap and unsigned ordering
        cases = [(0x1000, 0x2000, 0x1008, 0x1007, 'loop'),
                 (0x1000, 0x2000, 0x1008, 0x1008, 'fall'),
                 (0x1000, 0x2000, 0x1007, 0x1008, 'tail'),
                 (0xfffffffc, 0xffffffff, 0xfffffffe, 0xffffffff, 'fall'),
                 (0x7ffffffc, 0xffffffff, 0x80000000, 0x80000001, 'tail'),
                 (0x80000000, 0xffffffff, 0x80000008, 0x80000008, 'fall'),
                 (0x1000, 0xffffffff, 0x7fffffff, 0x80000000, 'fall'),
                 (0x1000, 0xffffffff, 0x80000000, 0x7fffffff, 'loop')]
        for head, limit, a0, node, path in cases:
            with self.subTest(head=head, a0=a0, node=node):
                s, m = self.state(head, limit, a0, node)
                before = m.data.copy()
                s.run(self.heap)
                regs = expected_regs(head, limit, a0); regs[17] = node
                trace = PREFIX_TRACE + [loop.LOAD, loop.BRANCH, model.SECOND]
                if path == 'loop':
                    regs[13], regs[15] = head, node
                    trace += [loop.MOVE_PREV, loop.MOVE_NEXT, loop.JUMP]
                    pc = 0x2000013c
                else:
                    regs[14] = (head + 8) & 0xffffffff
                    trace += [model.ADD, model.COMPARE]
                    pc = model.TAIL if path == 'tail' else model.FALLTHROUGH
                self.assertEqual((s.pc, s.regs, s.trace), (pc, regs, trace))
                self.assertEqual(m.events, PREFIX_EVENTS + [('read', head, 4)])
                self.assertEqual(m.data, after_port_write(before))

    def test_earlier_branches_remain_bounded(self):
        for limit, a0, node, pc in ((0x1000, 1, 0x1010, 0x20000126),
                                    (0x2000, 1, 0x1010, 0x2000013c)):
            with self.subTest(pc=pc):
                s, m = self.state(0x1000, limit, a0, node)
                before = m.data.copy()
                s.run(self.heap)
                regs = expected_regs(0x1000, limit, a0)
                if pc == 0x20000126:
                    regs[15] = 0x40024000
                    trace = PREFIX_TRACE + [0x200001d8, 0x200001dc, 0x20000122]
                    events = PREFIX_EVENTS + [('write', entry.PORT, bytes.fromhex('78563412'))]
                    data = before
                else:
                    regs[17], regs[13], regs[15] = node, 0x1000, node
                    trace = PREFIX_TRACE + [loop.LOAD, loop.BRANCH, loop.MOVE_PREV, loop.MOVE_NEXT, loop.JUMP]
                    events = PREFIX_EVENTS + [('read', 0x1000, 4)]
                    data = after_port_write(before)
                self.assertEqual((s.pc, s.regs, s.trace), (pc, regs, trace))
                self.assertEqual((m.events, m.data), (events, data))

    def test_fault_state(self):
        for kind in ('unaligned', 'unmapped', 'short', 'long'):
            with self.subTest(kind=kind):
                head = 0x1001 if kind == 'unaligned' else 0x1000
                s, m = self.state(head, 0x2000, 0x1008, 0x1008)
                if kind == 'unmapped': del m.data[head+3]
                if kind in ('short', 'long'):
                    read = m.read
                    def bad(addr, size):
                        data = read(addr, size)
                        return (data[:-1] if kind == 'short' else data + b'\0') if addr == head else data
                    m.read = bad
                before = m.data.copy()
                message = {'unaligned': 'unaligned read', 'unmapped': 'unmapped read',
                           'short': 'memory read width', 'long': 'memory read width'}[kind]
                with self.assertRaisesRegex(ValueError, '^' + message + '$'): s.run(self.heap)
                self.assertEqual((s.pc, s.regs, s.trace), (loop.LOAD, expected_regs(head, 0x2000, 0x1008), PREFIX_TRACE))
                self.assertEqual(m.events, PREFIX_EVENTS + ([] if kind == 'unaligned' else [('read', head, 4)]))
                self.assertEqual(m.data, after_port_write(before))

    def test_entry_prefix_and_restore_faults(self):
        # The fixed instruction addresses are aligned; alignment faults are tested
        # at the variable node load above, not fabricated at these fixed accesses.
        stages = {
            'entry read': (0x20000114, 0, 'read', entry.PORT),
            'entry write': (0x20000118, 1, 'write', entry.PORT),
            'head read': (0x2000012c, 2, 'read', 0x20003194),
            'limit read': (0x20000134, 3, 'read', 0x2000318c),
            'restore': (0x20000122, 4, 'write', entry.PORT),
        }
        for stage, (pc, event_index, access, address) in stages.items():
            kinds = ('unmapped', 'short', 'long') if access == 'read' else ('unmapped',)
            for kind in kinds:
                with self.subTest(stage=stage, kind=kind):
                    s, m = self.state(0x1000, 0x1000, 1, 0x1010)
                    original_read, original_write = m.read, m.write
                    if access == 'read':
                        def faulty_read(addr, size):
                            if addr == address:
                                if kind == 'unmapped':
                                    m.events.append(('read', addr, size))
                                    raise ValueError('unmapped read')
                                result = original_read(addr, size)
                                return result[:-1] if kind == 'short' else result + b'\0'
                            return original_read(addr, size)
                        m.read = faulty_read
                    else:
                        def faulty_write(addr, data):
                            if len(m.events) == event_index:
                                m.events.append(('write', addr, bytes(data)))
                                raise ValueError('unmapped write')
                            return original_write(addr, data)
                        m.write = faulty_write
                    before = m.data.copy()
                    message = ('memory read width' if kind in ('short', 'long')
                               else 'unmapped ' + access)
                    with self.assertRaisesRegex(ValueError, '^' + message + '$'):
                        s.run(self.heap)
                    regs = list(range(32)); regs[10] = 1; regs[15] = 0x40024000
                    trace = [0x20000110]
                    if event_index >= 1:
                        regs[16] = 0x12345678
                        trace += [0x20000114]
                    if event_index >= 2:
                        trace += [0x20000118, 0x2000011c, 0x20000120, 0x20000128]
                        regs[15] = 0x20003000
                    if event_index >= 3:
                        regs[28] = 0x1000
                        trace += [0x2000012c, 0x20000130]
                    if event_index == 4:
                        regs[6], regs[13], regs[15] = 0x1000, 0, 0x40024000
                        trace += [0x20000134, 0x20000138, 0x2000013a,
                                  0x2000013c, 0x200001d8, 0x200001dc]
                    events = PREFIX_EVENTS[:event_index]
                    events += ([('read', address, 4)] if access == 'read' else
                               [('write', address, bytes(4) if event_index == 1
                                 else bytes.fromhex('78563412'))])
                    self.assertEqual((s.pc, s.regs, s.trace), (pc, regs, trace))
                    self.assertEqual(m.events, events)
                    self.assertEqual(m.data, after_port_write(before) if event_index >= 2 else before)


if __name__ == '__main__': unittest.main()
