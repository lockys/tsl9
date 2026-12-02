import unittest
from hashlib import sha256
from unittest.mock import patch
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_null as model
import reference_40068 as ref


class Memory(bridge.Memory):
    def __init__(self, fail=0):
        super().__init__()
        self.events = []
        self.fail = fail
        self.writes = 0

    def read(self, addr, size):
        self.events.append(('read', addr, size))
        return super().read(addr, size)

    def write(self, addr, data):
        self.events.append(('write', addr, bytes(data)))
        self.writes += 1
        if self.writes == self.fail:
            raise ValueError('synthetic write fault')
        return super().write(addr, data)


class NullPath(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def memory(self, fail=0):
        mem = Memory(fail)
        mem.map(entry.PORT, bytes.fromhex('78563412'))
        return mem

    def test_zero_preserves_other_registers_and_restores_port(self):
        regs = list(range(32)); regs[10] = 0
        mem = self.memory()
        state = model.run(self.heap, regs, mem)
        expected = regs.copy(); expected[15] = 0x40024000; expected[16] = 0x12345678
        self.assertEqual(state.regs, expected)
        self.assertEqual(state.pc, model.RET)
        self.assertEqual(state.trace, [0x20000110, 0x20000114, 0x20000118, 0x2000011c, 0x20000120, 0x20000122])
        self.assertEqual(mem.events, [('read', entry.PORT, 4), ('write', entry.PORT, bytes(4)), ('write', entry.PORT, bytes.fromhex('78563412'))])
        self.assertEqual(bytes(mem.data[entry.PORT+i] for i in range(4)), bytes.fromhex('78563412'))

    def test_nonzero_stops_at_other_path_without_restore(self):
        for value in (1, 0x80000000, 0xffffffff):
            with self.subTest(value=value):
                regs = [0] * 32; regs[10] = value
                mem = self.memory()
                state = model.run(self.heap, regs, mem)
                self.assertEqual(state.pc, model.NONZERO)
                self.assertEqual(state.trace[-1], model.BRANCH)
                self.assertEqual(mem.events, [('read', entry.PORT, 4), ('write', entry.PORT, bytes(4))])

    def test_failed_restore_leaves_prior_zero_write(self):
        mem = self.memory(fail=2)
        with self.assertRaisesRegex(ValueError, 'synthetic write fault'):
            model.run(self.heap, [0] * 32, mem)
        self.assertEqual(mem.events, [('read', entry.PORT, 4), ('write', entry.PORT, bytes(4)), ('write', entry.PORT, bytes.fromhex('78563412'))])
        self.assertEqual(bytes(mem.data[entry.PORT+i] for i in range(4)), bytes(4))

    def test_each_tail_byte_rejected_after_digest_recomputed(self):
        for off in range(model.BRANCH-entry.ENTRY, model.NONZERO-entry.ENTRY):
            changed = bytearray(self.heap); changed[off] ^= 1
            with self.subTest(off=off), patch.object(entry, 'DIGEST', sha256(changed).hexdigest()):
                with self.assertRaisesRegex(ValueError, 'ledger'):
                    model.run(changed, [0] * 32, self.memory())

    def test_ret_is_not_executed(self):
        regs = [0] * 32; regs[1] = 0x12345679
        state = model.run(self.heap, regs, self.memory())
        self.assertEqual(state.pc, model.RET)
        self.assertEqual(state.regs[1], 0x12345679)


if __name__ == '__main__':
    unittest.main()
