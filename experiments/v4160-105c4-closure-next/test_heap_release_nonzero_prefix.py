import unittest
from hashlib import sha256
from unittest.mock import patch
import heap_release_nonzero_prefix as model
import heap_release_entry as entry
import heap_copy_bridge as bridge
import reference_40068 as ref


class Memory(bridge.Memory):
    def __init__(self, alias=False):
        super().__init__()
        self.events = []
        self.alias = alias

    def read(self, address, size):
        self.events.append(('read', address, size))
        if self.alias and address == 0x20003194:
            address = entry.PORT
        return super().read(address, size)

    def write(self, address, data):
        self.events.append(('write', address, bytes(data)))
        return super().write(address, data)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def memory(self, alias=False):
        m = Memory(alias)
        m.map(entry.PORT, bytes.fromhex('78563412'))
        if not alias:
            m.map(0x20003194, bytes.fromhex('efbeadde'))
        m.map(0x2000318c, bytes.fromhex('44332211'))
        return m

    def test_registers_events_trace_and_alias(self):
        for alias in (False, True):
            with self.subTest(alias=alias):
                m = self.memory(alias)
                regs = list(range(32))
                regs[10] = entry.PORT
                s = model.Machine(regs, m).run(self.heap)
                expected = regs.copy()
                expected[16] = 0x12345678
                expected[28] = 0 if alias else 0xdeadbeef
                expected[6] = 0x11223344
                expected[13] = 0
                expected[15] = expected[28]
                self.assertEqual(s.regs, expected)
                self.assertEqual(s.pc, model.STOP)
                self.assertEqual(s.trace, [0x20000110, 0x20000114, 0x20000118, 0x2000011c, 0x20000120, 0x20000128, 0x2000012c, 0x20000130, 0x20000134, 0x20000138, 0x2000013a])
                self.assertEqual(m.events, [('read', entry.PORT, 4), ('write', entry.PORT, bytes(4)), ('read', 0x20003194, 4), ('read', 0x2000318c, 4)])

    def test_faults_commit_only_prior_instructions(self):
        for missing, pc, prior in ((0x20003194, 0x2000012c, 0x20000128), (0x2000318c, 0x20000134, 0x20000130)):
            with self.subTest(pc=pc):
                m = self.memory()
                del m.data[missing + 3]
                regs = [0] * 32
                regs[10] = 1
                regs[6], regs[28] = 0x111, 0x222
                s = model.Machine(regs, m)
                with self.assertRaisesRegex(ValueError, 'unmapped read'):
                    s.run(self.heap)
                self.assertEqual(s.pc, pc)
                self.assertEqual(s.trace[-1], prior)
                self.assertEqual(m.events[-1], ('read', missing, 4))
                self.assertEqual(s.regs[6], 0x111)
                self.assertEqual(s.regs[28], 0x222 if pc == 0x2000012c else 0xdeadbeef)
                self.assertEqual(bytes(m.data[entry.PORT+i] for i in range(4)), bytes(4))

    def test_zero_does_not_take_nonzero_branch(self):
        m = self.memory()
        s = model.Machine([0]*32, m)
        with self.assertRaisesRegex(ValueError, 'nonzero'):
            s.run(self.heap)
        self.assertEqual(s.pc, model.BRANCH)
        self.assertEqual(len(m.events), 2)

    def test_each_ledger_byte_rejects_rehashed_mutation(self):
        positions = list(range(18)) + list(range(model.NONZERO-entry.ENTRY, model.STOP-entry.ENTRY+4))
        for off in positions:
            with self.subTest(offset=off):
                changed = bytearray(self.heap)
                changed[off] ^= 1
                with patch.object(entry, 'DIGEST', sha256(changed).hexdigest()):
                    with self.assertRaisesRegex(ValueError, 'ledger'):
                        model.validate(changed)


if __name__ == '__main__':
    unittest.main()
