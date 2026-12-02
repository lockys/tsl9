import hashlib
import unittest
from unittest.mock import patch

import reference_40068 as ref
import reference_deallocate_prefix as model


class PrefixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = ref.CARRIER.read_bytes()

    def run_case(self, sp, mmio=0x87654321):
        regs = {'sp': sp, 's0': 0x11223344, 's1': 0x55667788,
                'ra': 0xaabbccdd, 'a0': 0xdeadbeef}
        memory = {}
        for addr in ((sp - 8) & model.MASK, (sp - 12) & model.MASK,
                     (sp - 4) & model.MASK, 0x4002420c):
            for i in range(4):
                memory[(addr + i) & model.MASK] = 0
        for i, b in enumerate(mmio.to_bytes(4, 'little')):
            memory[0x4002420c + i] = b
        before = memory.copy()
        r, m, events, pc = model.execute(self.raw, regs, memory)
        saved = (sp - 16) & model.MASK
        observed = 0xaabbccdd if sp == 0x40024210 else mmio
        expected_events = [('store', (saved + 8) & model.MASK, 4, 0x11223344),
                           ('store', (saved + 4) & model.MASK, 4, 0x55667788),
                           ('store', (saved + 12) & model.MASK, 4, 0xaabbccdd),
                           ('load', 0x4002420c, 4, observed),
                           ('store', 0x4002420c, 4, 0), ('fence.i',)]
        expected_memory = before.copy()
        for kind, *args in expected_events:
            if kind == 'store':
                addr, _, value = args
                for i, b in enumerate(value.to_bytes(4, 'little')):
                    expected_memory[(addr + i) & model.MASK] = b
        self.assertEqual(events, expected_events)
        self.assertEqual(m, expected_memory)
        self.assertEqual(r, {**regs, 'sp': saved, 's0': 0x40024000, 's1': observed})
        self.assertEqual(pc, 0x431d2)
        self.assertEqual(memory, before)

    def test_normal_alias_and_wrap(self):
        for sp in (0x1000, 0x40024210, 4):
            with self.subTest(sp=sp):
                self.run_case(sp)

    def test_missing_mapping(self):
        regs = dict(sp=0x1000, s0=1, s1=2, ra=3)
        with self.assertRaisesRegex(ValueError, 'unmapped'):
            model.execute(self.raw, regs, {})
        memory = {a: 0 for a in range(0xff4, 0x1000)}
        memory.update({0x4002420c + i: 0 for i in range(3)})
        original = memory.copy()
        with self.assertRaisesRegex(ValueError, 'unmapped'):
            model.execute(self.raw, regs, memory)
        self.assertEqual(memory, original)

    def test_snapshot_survives_mutation_during_register_iteration(self):
        raw = bytearray(self.raw)
        regs = dict(sp=0x1000, s0=1, s1=2, ra=3)
        memory = {a: 0 for a in range(0xff4, 0x1000)}
        memory.update({0x4002420c + i: 0 for i in range(4)})
        expected = model.execute(self.raw, regs, memory)

        class MutatingRegisters(dict):
            def items(self):
                raw[0x431c6 - ref.BASE] ^= 1
                return super().items()

        self.assertEqual(model.execute(raw, MutatingRegisters(regs), memory), expected)
        self.assertNotEqual(raw, self.raw)
        with self.assertRaisesRegex(ValueError, 'carrier identity'):
            model.execute(raw, regs, memory)

    def test_invalid_parameters(self):
        regs = dict(sp=0x1000, s0=1, s1=2, ra=3)
        with self.assertRaisesRegex(ValueError, 'missing register'):
            model.execute(self.raw, {'sp': 0}, {})
        with self.assertRaisesRegex(ValueError, 'invalid memory mapping'):
            model.execute(self.raw, regs, {0: 256})
        # Type errors are not promised to be normalized to ValueError.
        with self.assertRaises(TypeError):
            model.execute(self.raw, {**regs, 'sp': 'invalid'}, {})

    def test_mutated_ledger_even_with_replaced_hash(self):
        raw = bytearray(self.raw)
        raw[0x431ba - ref.BASE] ^= 4
        digest = hashlib.sha256(raw).hexdigest()
        regs = dict(sp=0x1000, s0=1, s1=2, ra=3)
        with patch.object(ref, 'DIGEST', digest):
            with self.assertRaisesRegex(ValueError, 'body'):
                model.execute(raw, regs, {})
            # Even a simultaneously altered inspector ledger cannot authorize it.
            rows = list(ref.ROWS)
            rows[0] = (0x431ba, raw[0x431ba-ref.BASE:0x431bc-ref.BASE].hex())
            with patch.object(ref, 'ROWS', rows):
                with self.assertRaisesRegex(ValueError, 'unknown instruction'):
                    model.execute(raw, regs, {})


if __name__ == '__main__':
    unittest.main()
