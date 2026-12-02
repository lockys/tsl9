import json
import unittest
from hashlib import sha256
from unittest.mock import patch

import heap_release_flag_branch as model
import heap_release_entry as entry
import heap_release_loop_step as loop
import heap_release_range_step as ranges
import reference_40068 as ref
from test_heap_release_loop_step import Tests as Fixture, PREFIX_TRACE, PREFIX_EVENTS, expected_regs, after_port_write


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def test_evidence_and_mutations(self):
        ops = json.loads((ref.ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_text(encoding='utf-8'))['selected_functions'][1]['operations']
        for pc, raw in model.LEDGER.items():
            op = next(x for x in ops if x['addr'] == pc)
            self.assertEqual((bytes.fromhex(op['bytes']), op['source_flash_PC']), (raw, 0x40380 + pc-entry.ENTRY))
            model.decode(pc, raw)
            for i in range(len(raw)):
                changed = bytearray(self.heap); changed[pc-entry.ENTRY+i] ^= 1; changed = bytes(changed)
                with patch.object(entry, 'DIGEST', sha256(changed).hexdigest()):
                    with self.assertRaisesRegex(ValueError, 'ledger'): model.validate(changed)
        with self.assertRaises(ValueError): model.validate(bytearray(self.heap))
        self.assertEqual(model.decode(0x2000015a, bytes.fromhex('6319e600')), ('bne', 12, 14, 0x2000016c))
        self.assertEqual(0x2000015a + len(bytes.fromhex('6319e600')), 0x2000015e)

    def check_destination(self, flag, destination):
        old, mem = Fixture().setup_state(0x1000, 0xffffffff, 0x1008, 0x1008)
        mem.map(0x1006, flag.to_bytes(2, 'little'))
        s = model.Machine(old.regs, mem).run(self.heap)
        self.assertEqual(s.pc, destination)
        self.assertNotIn(destination, s.trace)

    def test_branch_oracle_rejects_bad_destination_and_direction(self):
        with patch.object(model, 'DIFFERENT', 0x20000170):
            with self.assertRaises(AssertionError):
                self.check_destination(0x8000, 0x2000016c)
        decode = model.decode
        def inverted(pc, data):
            op = decode(pc, data)
            if pc == 0x2000015a:
                return ('bne', 14, 14, op[3])
            return op
        with patch.object(model, 'decode', side_effect=inverted):
            with self.assertRaises(AssertionError):
                self.check_destination(0x8000, 0x2000016c)
        def inverted_equal(pc, data):
            op = decode(pc, data)
            if pc == 0x2000015a:
                return ('bne', 12, 0, op[3])
            return op
        with patch.object(model, 'decode', side_effect=inverted_equal):
            with self.assertRaises(AssertionError):
                self.check_destination(0x8001, 0x2000015e)

    def test_both_directions_and_boundaries(self):
        for flag in (0, 0x8000, 0x8001, 0x8002, 0xffff):
            with self.subTest(flag=flag):
                old, mem = Fixture().setup_state(0x1000, 0xffffffff, 0x1008, 0x1008)
                mem.map(0x1006, flag.to_bytes(2, 'little'))
                before = mem.data.copy()
                s = model.Machine(old.regs, mem).run(self.heap)
                expected = expected_regs(0x1000, 0xffffffff, 0x1008)
                expected[17], expected[12], expected[14] = 0x1008, flag, 0x8001
                self.assertEqual(s.regs, expected)
                self.assertEqual(s.pc, 0x2000015e if flag == 0x8001 else 0x2000016c)
                self.assertEqual(s.trace, PREFIX_TRACE + [loop.LOAD, loop.BRANCH, ranges.SECOND, ranges.ADD, ranges.COMPARE, 0x20000154, model.LUI, model.ADD, model.BRANCH])
                self.assertEqual(mem.events, PREFIX_EVENTS + [('read', 0x1000, 4), ('read', 0x1006, 2)])
                self.assertEqual(mem.data, after_port_write(before))
                self.assertNotIn(s.pc, s.trace)

    def test_unreached_paths(self):
        for limit, a0, node, pc in [(0x1000, 1, 0x1010, 0x20000126), (0x2000, 1, 0x1010, 0x2000013c), (0x2000, 0x1007, 0x1008, ranges.TAIL)]:
            old, mem = Fixture().setup_state(0x1000, limit, a0, node)
            s = model.Machine(old.regs, mem).run(self.heap)
            self.assertEqual(s.pc, pc)
            self.assertTrue(all(p not in s.trace for p in model.LEDGER))
            self.assertFalse(any(e[0] == 'read' and e[2] == 2 for e in mem.events))

    def test_zero_argument_commits_common_prefix_then_rejects(self):
        old, mem = Fixture().setup_state(0x1000, 0x2000, 0, 0x1008)
        before = mem.data.copy()
        s = model.Machine(old.regs, mem)
        with self.assertRaisesRegex(ValueError, 'nonzero a0 required'):
            s.run(self.heap)
        expected = list(range(32))
        expected[10], expected[15], expected[16] = 0, 0x40024000, 0x12345678
        self.assertEqual(s.regs, expected)
        self.assertEqual(s.pc, 0x20000120)
        self.assertEqual(s.trace, [0x20000110, 0x20000114, 0x20000118, 0x2000011c])
        self.assertEqual(mem.events, [('read', entry.PORT, 4), ('write', entry.PORT, bytes(4))])
        self.assertEqual(mem.data, after_port_write(before))

    def test_fault_preserves_boundary(self):
        old, mem = Fixture().setup_state(0x1000, 0xffffffff, 0x1008, 0x1008)
        mem.map(0x1006, b'\x01')
        s = model.Machine(old.regs, mem)
        with self.assertRaisesRegex(ValueError, 'unmapped read'): s.run(self.heap)
        self.assertEqual(s.pc, 0x20000154)
        self.assertTrue(all(p not in s.trace for p in model.LEDGER))


if __name__ == '__main__': unittest.main()
