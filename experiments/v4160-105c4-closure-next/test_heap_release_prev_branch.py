import json
from pathlib import Path
import unittest
from hashlib import sha256
from unittest.mock import patch

import heap_release_prev_branch as model
import heap_release_entry as entry
import heap_copy_bridge as bridge
import reference_40068 as ref

EXPECTED = {0x2000018c: ('lui', 10, 0x20003000),
            0x20000190: ('lw', 10, 10, 400),
            0x20000194: ('beq', 10, 15, 0x200001ae)}
ADDR = 0x20003190


class Recording(bridge.Memory):
    def __init__(self):
        super().__init__()
        self.events = []
    def read(self, addr, size):
        self.events.append(('read', addr, size))
        return super().read(addr, size)
    def write(self, addr, data):
        self.events.append(('write', addr, bytes(data)))
        return super().write(addr, data)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def make(self, value=0x12345678, a5=0x12345678):
        mem = Recording(); mem.map(ADDR, value.to_bytes(4, 'little'))
        regs = [0] + [((i * 0x1010101) & 0xffffffff) for i in range(1, 32)]
        regs[15] = a5
        return model.Machine(regs, mem), mem

    def test_evidence_and_isolated_ledger_mutations(self):
        ops = json.loads((ref.ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_text(encoding='utf-8'))['selected_functions'][1]['operations']
        for pc, expected in EXPECTED.items():
            evidence = next(x for x in ops if x['addr'] == pc)
            self.assertEqual((bytes.fromhex(evidence['bytes']), evidence['source_flash_PC']), (model.LEDGER[pc], 0x40380 + pc - entry.ENTRY))
            self.assertEqual(model.decode(pc, model.LEDGER[pc]), expected)
            bad = bytearray(self.heap); bad[pc-entry.ENTRY] ^= 1
            # Bypass digest and upstream identity separately: exercise this ledger itself.
            with patch.object(model.previous, 'validate'), patch.object(entry, 'DIGEST', sha256(bad).hexdigest()):
                with self.assertRaises(ValueError): model.validate(bytes(bad))
            altered = list(expected); altered[-1] ^= 4
            with patch.dict(model.OPS, {pc: tuple(altered)}):
                self.assertNotEqual(model.decode(pc, model.LEDGER[pc]), expected)

    def check_oracle(self, machine, value, a5):
        _, mem = self.make(value, a5)
        # Map the wrong-LUI address too: a mutation must be caught by events,
        # not merely because an alternate address happens to be unmapped.
        mem.map(ADDR + 0x1000, value.to_bytes(4, 'little'))
        regs = [0] + [((i * 0x1010101) & 0xffffffff) for i in range(1, 32)]
        regs[15] = a5
        state = machine(regs, mem); before = mem.data.copy()
        state.run(self.heap); regs[10] = value
        self.assertEqual(state.regs, regs)
        self.assertEqual(state.pc, 0x200001ae if value == a5 else 0x20000198)
        self.assertEqual(state.trace, [0x2000018c, 0x20000190, 0x20000194])
        self.assertEqual(mem.events, [('read', ADDR, 4)])
        self.assertEqual(mem.data, before)

    def test_boundary_full_state_and_memory(self):
        for value, a5 in [(0, 0), (0xffffffff, 0xffffffff), (0, 1), (0xffffffff, 0xfffffffe), (0x80000000, 0x7fffffff), (ADDR, ADDR)]:
            with self.subTest(value=value, a5=a5):
                self.check_oracle(model.Machine, value, a5)

    def test_executor_source_mutations_against_same_oracle(self):
        source = Path(model.__file__).read_text(encoding='utf-8')
        mutations = [
            ('self.regs[op[1]] = op[2]', 'self.regs[op[1]] = op[2] + 0x1000'),
            ("int.from_bytes(value, 'little')", "int.from_bytes(value, 'big')"),
            ('self.regs[op[1]] == self.regs[op[2]]', 'self.regs[op[1]] != self.regs[op[2]]'),
            ('next_pc = op[3]', 'next_pc = op[3] + 2'),
            ('self.trace.append(pc)', 'self.trace.append(pc + 2)'),
        ]
        for old, new in mutations:
            with self.subTest(mutation=old):
                self.assertEqual(source.count(old), 1)
                namespace = {'__name__': 'isolated_mutant'}
                exec(compile(source.replace(old, new), '<isolated-mutant>', 'exec'), namespace)
                with self.assertRaises(AssertionError):
                    self.check_oracle(namespace['Machine'], 0x12345678, 0x12345678)

    def test_faults_preserve_prior_commits(self):
        for fault in ('unmapped', 'exception', 'short0', 'short3', 'long'):
            with self.subTest(fault=fault):
                state, mem = self.make(); regs = state.regs.copy(); before = mem.data.copy()
                read = mem.read
                if fault == 'unmapped': mem.data.clear(); before = {}
                else:
                    def bad(addr, size):
                        data = read(addr, size)
                        if fault == 'exception': raise ValueError('backend')
                        return {'short0': b'', 'short3': data[:3], 'long': data + b'\0'}[fault]
                    mem.read = bad
                with self.assertRaises(ValueError): state.run(self.heap)
                regs[10] = 0x20003000
                self.assertEqual(state.regs, regs)
                self.assertEqual(state.pc, 0x20000190)
                self.assertEqual(state.trace, [0x2000018c])
                self.assertEqual(mem.events, [('read', ADDR, 4)])
                self.assertEqual(mem.data, before)

    def test_backend_side_effect_before_fault_or_short_read(self):
        for fault in ('raise', 'short'):
            with self.subTest(fault=fault):
                state, mem = self.make(); regs = state.regs.copy(); before = mem.data.copy()
                def bad(addr, size):
                    mem.events.append(('read', addr, size))
                    mem.data[ADDR + 1] = 0xa5
                    if fault == 'raise':
                        raise ValueError('backend')
                    return bytes(mem.data[addr + i] for i in range(3))
                mem.read = bad
                with self.assertRaises(ValueError): state.run(self.heap)
                regs[10] = 0x20003000; before[ADDR + 1] = 0xa5
                self.assertEqual(state.regs, regs)
                self.assertEqual(state.pc, 0x20000190)
                self.assertEqual(state.trace, [0x2000018c])
                self.assertEqual(mem.events, [('read', ADDR, 4)])
                self.assertEqual(mem.data, before)

    def test_alignment_fault_and_mutated_branch(self):
        state, mem = self.make(); regs = state.regs.copy(); before = mem.data.copy()
        with patch.dict(model.OPS, {model.LOAD: ('lw', 10, 10, 401)}):
            with self.assertRaisesRegex(ValueError, 'unaligned read'): state.run(self.heap)
        regs[10] = 0x20003000
        self.assertEqual((state.pc, state.trace, state.regs, mem.events, mem.data), (model.LOAD, [model.START], regs, [], before))
        state, _ = self.make()
        with patch.dict(model.OPS, {model.BRANCH: ('beq', 10, 15, 0x200001b0)}): state.run(self.heap)
        self.assertNotEqual(state.pc, 0x200001ae)


if __name__ == '__main__': unittest.main()
