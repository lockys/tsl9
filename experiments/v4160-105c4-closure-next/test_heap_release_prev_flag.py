import json
from pathlib import Path
from hashlib import sha256
import unittest
from unittest.mock import patch

import heap_release_prev_flag as model
import heap_release_prev_branch as previous
import heap_release_entry as entry
import heap_copy_bridge as bridge
import reference_40068 as ref


class Recording(bridge.Memory):
    def __init__(self):
        super().__init__()
        self.events = []

    def read(self, addr, size):
        self.events.append(('read', addr, size))
        return super().read(addr, size)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def oracle(self, machine, base, value):
        addr = (base + 6) & 0xffffffff
        mem = Recording()
        mem.map(addr, value.to_bytes(2, 'little'))
        mem.map((addr + 2) & 0xffffffff, value.to_bytes(2, 'little'))
        regs = [0] + [i * 0x1010101 for i in range(1, 32)]
        regs[13] = base
        state = machine(regs, mem)
        before = mem.data.copy()
        state.run(self.heap)
        regs[10] = value
        self.assertEqual(state.regs, regs)
        self.assertEqual(state.pc, 0x200001ae if value else 0x2000019c)
        self.assertEqual(state.trace, [0x20000198, 0x2000019a])
        self.assertEqual(mem.events, [('read', addr, 2)])
        self.assertEqual(mem.data, before)

    def test_evidence_and_ledger(self):
        ops = json.loads((ref.ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_text(encoding='utf-8'))['selected_functions'][1]['operations']
        expected = {0x20000198: ('ea22', 'qk.c.lhu a0, 6(a3)', 'fld ft5, 152(sp)', ('lhu', 10, 13, 6)),
                    0x2000019a: ('11e9', 'bnez a0, 0x200001ae', None, ('bnez', 10, 0x200001ae))}
        for pc, (raw, opcode, standard, decoded) in expected.items():
            item = next(x for x in ops if x['addr'] == pc)
            self.assertEqual((item['bytes'], item['opcode'], item.get('standard_decoder_opcode'), item['source_flash_PC']), (raw, opcode, standard, 0x40380 + pc - entry.ENTRY))
            self.assertEqual(model.decode(pc, bytes.fromhex(raw)), decoded)
            bad = bytearray(self.heap); bad[pc-entry.ENTRY] ^= 1
            with patch.object(model.previous, 'validate'), patch.object(entry, 'DIGEST', sha256(bad).hexdigest()):
                with self.assertRaises(ValueError): model.validate(bytes(bad))

    def test_state_boundaries_and_wrapping(self):
        for base in (0x1000, 0xfffffffa, 0xfffffffc):
            for value in (0, 1, 0x100, 0x8000, 0xffff, 0x1234):
                with self.subTest(base=base, value=value): self.oracle(model.Machine, base, value)

    def test_mutants(self):
        source = Path(model.__file__).read_text(encoding='utf-8')
        mutations = [(' + op[3])', ' + op[3] + 2)'),
                     ("int.from_bytes(value, 'little')", "int.from_bytes(value, 'big')"),
                     ('self.regs[op[1]] != 0', 'self.regs[op[1]] == 0'),
                     ('next_pc = op[2]', 'next_pc = op[2] + 2'),
                     ('self.trace.append(pc)', 'self.trace.append(pc + 2)')]
        for old, new in mutations:
            with self.subTest(old=old):
                self.assertEqual(source.count(old), 1)
                namespace = {'__name__': 'mutant'}
                exec(compile(source.replace(old, new), '<mutant>', 'exec'), namespace)
                with self.assertRaises(AssertionError): self.oracle(namespace['Machine'], 0x1000, 0x1234)

    def test_faults(self):
        for fault in ('unaligned', 'unmapped', 'raise', 'short', 'long'):
            with self.subTest(fault=fault):
                mem = Recording(); mem.map(0x1006, b'\x34\x12')
                regs = [0] * 32; regs[13] = 0x1001 if fault == 'unaligned' else 0x1000
                state = model.Machine(regs, mem)
                if fault == 'unmapped': mem.data.clear()
                if fault in ('raise', 'short', 'long'):
                    def bad(addr, size):
                        mem.events.append(('read', addr, size)); mem.data[0x1006] = 0xaa
                        if fault == 'raise': raise ValueError('backend')
                        return b'\xaa' if fault == 'short' else b'\xaa\x12\x00'
                    mem.read = bad
                before = mem.data.copy()
                with self.assertRaises(ValueError): state.run(self.heap)
                if fault in ('raise', 'short', 'long'): before[0x1006] = 0xaa
                self.assertEqual((state.pc, state.trace, state.regs, mem.data), (0x20000198, [], regs, before))
                self.assertEqual(mem.events, [] if fault == 'unaligned' else [('read', 0x1006, 2)])

    def test_chain_from_isolated_previous(self):
        mem = Recording(); mem.map(0x20003190, b'\x01\x00\x00\x00'); mem.map(0x1006, b'\x00\x00')
        regs = [0] * 32; regs[13] = 0x1000; regs[15] = 2
        first = previous.Machine(regs, mem).run(self.heap)
        self.assertEqual(first.pc, model.START)
        second = model.Machine(first.regs, mem).run(self.heap)
        self.assertEqual((second.pc, second.regs[10], first.trace + second.trace, mem.events),
                         (0x2000019c, 0, [0x2000018c, 0x20000190, 0x20000194, 0x20000198, 0x2000019a], [('read', 0x20003190, 4), ('read', 0x1006, 2)]))


if __name__ == '__main__': unittest.main()
