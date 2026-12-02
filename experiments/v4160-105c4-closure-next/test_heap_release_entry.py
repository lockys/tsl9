import unittest
from hashlib import sha256
from unittest.mock import patch
import heap_release_entry as entry
import heap_copy_bridge as bridge
import reference_40068 as ref


class RecordingMemory(bridge.Memory):
    def __init__(self, fail_write=False):
        super().__init__()
        self.events = []
        self.fail_write = fail_write

    def read(self, start, size):
        self.events.append(('read', start, size))
        return super().read(start, size)

    def write(self, start, data):
        self.events.append(('write', start, bytes(data)))
        if self.fail_write:
            raise ValueError('write fault')
        return super().write(start, data)


class FenceTrace(list):
    def __init__(self, events):
        super().__init__()
        self.events = events

    def append(self, pc):
        super().append(pc)
        if pc == 0x2000011c:
            self.events.append(('fence', pc))


def recording_state(mem, regs):
    state = entry.Machine(regs, mem)
    state.trace = FenceTrace(mem.events)
    return state


EXPECTED_EVENTS = [('read', 0x4002420c, 4),
                   ('write', 0x4002420c, b'\x00' * 4),
                   ('fence', 0x2000011c)]


class EntryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = ref.CARRIER.read_bytes()
        cls.heap = entry.checked_heap(cls.raw)

    def test_manual_typical_and_alias(self):
        mem = RecordingMemory()
        mem.map(entry.PORT - 1, bytes.fromhex('aa78563412bb'))
        regs = list(range(32))
        regs[10] = entry.PORT  # pointer aliases the synthetic port; no dereference of a0
        state = recording_state(mem, regs).run(self.heap)
        self.assertEqual(mem.events, EXPECTED_EVENTS)
        expected = regs.copy()
        expected[15], expected[16] = 0x40024000, 0x12345678
        self.assertEqual(state.regs, expected)
        self.assertEqual(state.pc, 0x20000120)
        self.assertEqual(state.trace, [0x20000110, 0x20000114, 0x20000118, 0x2000011c])
        self.assertEqual(mem.read(entry.PORT - 1, 6), bytes.fromhex('aa00000000bb'))

    def test_missing_read_fault_preserves_state(self):
        mem = RecordingMemory()
        mem.map(entry.PORT, b'\x01\x02\x03')
        state = recording_state(mem, [0] * 32)
        with self.assertRaisesRegex(ValueError, 'unmapped read'):
            state.run(self.heap)
        self.assertEqual(state.pc, 0x20000114)
        self.assertEqual(state.regs[15:17], [0x40024000, 0])
        self.assertEqual(state.trace, [0x20000110])
        self.assertEqual(mem.events, [('read', 0x4002420c, 4)])
        self.assertEqual(mem.read(entry.PORT, 3), b'\x01\x02\x03')

    def test_write_fault_after_read(self):
        mem = RecordingMemory(fail_write=True)
        mem.map(entry.PORT, bytes.fromhex('efbeadde'))
        state = recording_state(mem, [0] * 32)
        with self.assertRaisesRegex(ValueError, 'write fault'):
            state.run(self.heap)
        self.assertEqual(state.pc, 0x20000118)
        self.assertEqual(state.regs[16], 0xdeadbeef)
        self.assertEqual(state.trace, [0x20000110, 0x20000114])
        self.assertEqual(mem.events, EXPECTED_EVENTS[:2])
        self.assertEqual(mem.read(entry.PORT, 4), bytes.fromhex('efbeadde'))

    def test_event_oracle_rejects_semantic_mutants(self):
        # Fault-inject actual access semantics while running the interpreter.
        class DuplicateRead(RecordingMemory):
            def read(self, start, size):
                super().read(start, size)
                return super().read(start, size)

        class WriteBeforeRead(RecordingMemory):
            def read(self, start, size):
                super().write(start, bytes(4))
                return super().read(start, size)

            def write(self, start, data):
                pass  # The store was incorrectly moved before the load.

        for mutant in (DuplicateRead, WriteBeforeRead):
            with self.subTest(mutant=mutant.__name__):
                mem = mutant()
                mem.map(entry.PORT, bytes.fromhex('78563412'))
                recording_state(mem, [0] * 32).run(self.heap)
                with self.assertRaises(AssertionError):
                    self.assertEqual(mem.events, EXPECTED_EVENTS)

    def test_ranges_and_atomic_memory(self):
        mem = bridge.Memory()
        mem.map(0xfffffffc, b'abcd')
        with self.assertRaises(ValueError):
            mem.read(0xfffffffe, 4)
        with self.assertRaises(ValueError):
            mem.write(0xfffffffe, b'1234')
        self.assertEqual(mem.read(0xfffffffc, 4), b'abcd')
        with self.assertRaises(ValueError):
            mem.map(0xffffffff, b'ab')

    def test_mutations_even_with_recomputed_digest(self):
        for off in (0, 4, 8, 12, 16, 17):
            changed = bytearray(self.heap)
            changed[off] ^= 1
            with self.subTest(offset=off), patch.object(entry, 'DIGEST', sha256(changed).hexdigest()):
                with self.assertRaisesRegex(ValueError, 'ledger'):
                    entry.validate_heap(changed)
        changed = bytearray(self.heap)
        changed[-1] ^= 1
        with self.assertRaisesRegex(ValueError, 'digest'):
            entry.validate_heap(changed)
        raw = bytearray(self.raw)
        raw[0] ^= 1
        with self.assertRaisesRegex(ValueError, 'carrier identity'):
            entry.checked_heap(raw)


if __name__ == '__main__':
    unittest.main()
