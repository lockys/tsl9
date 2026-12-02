import unittest
from hashlib import sha256
from unittest.mock import patch
import heap_release_bounds as model
import heap_release_entry as entry
import heap_release_nonzero_prefix as prefix
import reference_40068 as ref
from test_heap_release_nonzero_prefix import Memory


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def setup_state(self, head, limit, alias=False):
        m = Memory(alias)
        m.map(entry.PORT, bytes.fromhex('78563412'))
        if not alias:
            m.map(0x20003194, head.to_bytes(4, 'little'))
        m.map(0x2000318c, limit.to_bytes(4, 'little'))
        regs = list(range(32))
        regs[10] = 1
        return model.Machine(regs, m), m

    def test_unsigned_comparison_and_events(self):
        for head, limit, taken in ((4, 5, False), (5, 5, True), (6, 5, True),
                                   (0xffffffff, 0x80000000, True),
                                   (0x7fffffff, 0x80000000, False),
                                   (0, 0xffffffff, False), (0xffffffff, 0, True)):
            with self.subTest(head=head, limit=limit):
                s, m = self.setup_state(head, limit)
                s.run(self.heap)
                self.assertEqual(s.pc, model.RET if taken else model.FALLTHROUGH)
                trace = [0x20000110, 0x20000114, 0x20000118, 0x2000011c,
                         0x20000120, 0x20000128, 0x2000012c, 0x20000130,
                         0x20000134, 0x20000138, 0x2000013a, model.BRANCH]
                self.assertEqual(s.trace, trace + ([model.TAIL, model.TAIL+4, model.RESTORE] if taken else []))
                events = [('read', entry.PORT, 4), ('write', entry.PORT, bytes(4)),
                          ('read', 0x20003194, 4), ('read', 0x2000318c, 4)]
                self.assertEqual(m.events, events + ([('write', entry.PORT, bytes.fromhex('78563412'))] if taken else []))
                self.assertEqual(s.regs[15], 0x40024000 if taken else head)
                self.assertEqual(s.regs[6], limit)
                self.assertEqual(s.regs[28], head)

    def test_alias_observes_prior_zero(self):
        s, m = self.setup_state(999, 0, alias=True)
        s.run(self.heap)
        self.assertEqual(s.regs[28], 0)
        self.assertEqual(s.pc, model.RET)
        self.assertEqual(m.events[-1], ('write', entry.PORT, bytes.fromhex('78563412')))

    def test_restore_fault_preserves_committed_state(self):
        s, m = self.setup_state(5, 5)
        original_write = m.write
        def fail_restore(address, data):
            if data != bytes(4):
                raise ValueError('restore fault')
            original_write(address, data)
        m.write = fail_restore
        with self.assertRaisesRegex(ValueError, 'restore fault'):
            s.run(self.heap)
        self.assertEqual(s.pc, model.RESTORE)
        self.assertEqual(s.trace[-3:], [model.BRANCH, model.TAIL, model.TAIL+4])
        self.assertEqual(s.regs[15], 0x40024000)
        self.assertEqual(s.regs[16], 0x12345678)
        self.assertEqual(bytes(m.data[entry.PORT+i] for i in range(4)), bytes(4))

    def test_bad_read_width_stops_at_failing_instruction(self):
        for address, pc in ((entry.PORT, 0x20000114), (0x20003194, 0x2000012c), (0x2000318c, 0x20000134)):
            for size in (3, 5):
                with self.subTest(address=address, size=size):
                    s, m = self.setup_state(5, 5)
                    original_read = m.read
                    def bad_read(addr, count):
                        data = original_read(addr, count)
                        return (data + b'\x00')[:size] if addr == address else data
                    m.read = bad_read
                    with self.assertRaisesRegex(ValueError, 'memory read width'):
                        s.run(self.heap)
                    self.assertEqual(s.pc, pc)
                    self.assertNotIn(pc, s.trace)

    def test_rehashed_mutation_rejected_and_immutable(self):
        positions = set(range(18)) | set(range(prefix.NONZERO-entry.ENTRY, prefix.STOP-entry.ENTRY+4))
        for pc, data in model.LEDGER.items():
            positions.update(range(pc-entry.ENTRY, pc-entry.ENTRY+len(data)))
        for off in sorted(positions):
            with self.subTest(offset=off):
                changed = bytearray(self.heap)
                changed[off] ^= 1
                changed = bytes(changed)
                with patch.object(entry, 'DIGEST', sha256(changed).hexdigest()):
                    with self.assertRaisesRegex(ValueError, 'ledger'):
                        model.validate(changed)
        with self.assertRaisesRegex(ValueError, 'immutable'):
            model.validate(bytearray(self.heap))


if __name__ == '__main__':
    unittest.main()
