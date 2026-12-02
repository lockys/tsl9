import json
import unittest
from hashlib import sha256
from unittest.mock import patch
import heap_release_loop_step as model
import heap_release_bounds as bounds
import heap_release_entry as entry
import heap_release_nonzero_prefix as prefix
import reference_40068 as ref
from test_heap_release_nonzero_prefix import Memory


PREFIX_TRACE = [0x20000110, 0x20000114, 0x20000118, 0x2000011c,
                0x20000120, 0x20000128, 0x2000012c, 0x20000130,
                0x20000134, 0x20000138, 0x2000013a, bounds.BRANCH]
PREFIX_EVENTS = [('read', entry.PORT, 4), ('write', entry.PORT, bytes(4)),
                 ('read', 0x20003194, 4), ('read', 0x2000318c, 4)]


def expected_regs(head, limit, a0):
    regs = list(range(32))
    regs[10], regs[6], regs[13] = a0, limit, 0
    regs[15], regs[16], regs[28] = head, 0x12345678, head
    return regs


def after_port_write(data, value=bytes(4)):
    result = data.copy()
    result.update({entry.PORT + i: b for i, b in enumerate(value)})
    return result


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def setup_state(self, head=0x1000, limit=0x2000, a0=1, node=0xabcdef01):
        m = Memory()
        m.map(entry.PORT, bytes.fromhex('78563412'))
        m.map(0x20003194, head.to_bytes(4, 'little'))
        m.map(0x2000318c, limit.to_bytes(4, 'little'))
        if head % 4 == 0 and head <= 0xfffffffc and head not in (entry.PORT, 0x20003194, 0x2000318c):
            m.map(head, node.to_bytes(4, 'little'))
        regs = list(range(32)); regs[10] = a0
        return model.Machine(regs, m), m

    def test_evidence_and_decode(self):
        evidence = json.loads((ref.ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_text(encoding='utf-8'))
        ops = evidence['selected_functions'][1]['operations']
        for pc, raw in model.LEDGER.items():
            op = next(x for x in ops if x['addr'] == pc)
            self.assertEqual(bytes.fromhex(op['bytes']), raw)
            model.decode(pc, raw)
        model.validate(self.heap)

    def test_boundary_and_events(self):
        for head, a0, taken in ((0x1000, 1, True), (0x1000, 0x1000, False),
                                (0x1000, 0x1001, False), (0x80000000, 0x7fffffff, True),
                                (0x7ffffffc, 0x80000000, False), (0, 0xffffffff, False)):
            with self.subTest(head=head, a0=a0):
                s, m = self.setup_state(head, 0xffffffff, a0)
                initial_memory = m.data.copy()
                s.run(self.heap)
                self.assertEqual(s.pc, bounds.BRANCH if taken else model.NEXT)
                self.assertEqual(s.trace, PREFIX_TRACE + [model.LOAD, model.BRANCH] +
                                 ([model.MOVE_PREV, model.MOVE_NEXT, model.JUMP] if taken else []))
                expected = expected_regs(head, 0xffffffff, a0)
                expected[17] = 0xabcdef01
                if taken:
                    expected[13], expected[15] = head, 0xabcdef01
                self.assertEqual(s.regs, expected)
                self.assertEqual(m.events, PREFIX_EVENTS + [('read', head, 4)])
                self.assertEqual(m.data, after_port_write(initial_memory))

    def test_fault_pc_and_width(self):
        for kind in ('unaligned', 'unmapped', 'short', 'long'):
            with self.subTest(kind=kind):
                s, m = self.setup_state(head=0x1001 if kind == 'unaligned' else 0x1000)
                if kind == 'unmapped': del m.data[0x1003]
                if kind in ('short', 'long'):
                    read = m.read
                    def bad(addr, size):
                        data = read(addr, size)
                        return (data[:-1] if kind == 'short' else data + b'\0') if addr == 0x1000 else data
                    m.read = bad
                initial_memory = m.data.copy()
                message = {'unaligned': 'unaligned read', 'unmapped': 'unmapped read',
                           'short': 'memory read width', 'long': 'memory read width'}[kind]
                with self.assertRaisesRegex(ValueError, message):
                    s.run(self.heap)
                self.assertEqual(s.pc, model.LOAD)
                self.assertEqual(s.trace, PREFIX_TRACE)
                head = 0x1001 if kind == 'unaligned' else 0x1000
                self.assertEqual(s.regs, expected_regs(head, 0x2000, 1))
                # No memory call at all for unaligned; other failures attempt exactly one read.
                self.assertEqual(m.events, PREFIX_EVENTS +
                                 ([] if kind == 'unaligned' else [('read', head, 4)]))
                self.assertEqual(m.data, after_port_write(initial_memory))

    def test_rehashed_each_ledger_byte(self):
        positions = set(range(18)) | set(range(prefix.NONZERO-entry.ENTRY, prefix.STOP-entry.ENTRY+4))
        for ledger in (bounds.LEDGER, model.LEDGER):
            for pc, data in ledger.items(): positions.update(range(pc-entry.ENTRY, pc-entry.ENTRY+len(data)))
        for off in sorted(positions):
            with self.subTest(off=off):
                changed = bytearray(self.heap); changed[off] ^= 1; changed = bytes(changed)
                with patch.object(entry, 'DIGEST', sha256(changed).hexdigest()):
                    with self.assertRaisesRegex(ValueError, 'ledger'): model.validate(changed)
        with self.assertRaisesRegex(ValueError, 'immutable'): model.validate(bytearray(self.heap))

    def test_bounds_taken_stops_without_loop_load(self):
        s, m = self.setup_state(0x1000, 0x1000)
        initial_memory = m.data.copy()
        s.run(self.heap)
        self.assertEqual(s.pc, bounds.RET)
        self.assertEqual(s.trace, PREFIX_TRACE + [bounds.TAIL, bounds.TAIL + 4, bounds.RESTORE])
        expected = expected_regs(0x1000, 0x1000, 1)
        expected[15] = 0x40024000
        self.assertEqual(s.regs, expected)
        self.assertEqual(m.events, PREFIX_EVENTS + [('write', entry.PORT, bytes.fromhex('78563412'))])
        self.assertEqual(m.data, initial_memory)


if __name__ == '__main__': unittest.main()
