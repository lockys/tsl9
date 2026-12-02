import json
import unittest
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch

import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_prev_merge as model
import heap_release_next_branch as next_model
import reference_40068 as ref

# Independent expected instruction sequence, not derived from the implementation.
EXPECTED = (
    (0x2000019c, 'de22'), (0x2000019e, '23a01601'),
    (0x200001a2, '2107'), (0x200001a4, 'be95'),
    (0x200001a6, 'a105'), (0x200001a8, 'cea2'),
    (0x200001aa, '7aa2'), (0x200001ac, 'b687'),
    (0x200001ae, '9843'), (0x200001b0, '63046702'),
)
PCS = [pc for pc, _ in EXPECTED]


class Memory(bridge.Memory):
    def __init__(self):
        super().__init__()
        self.events = []

    def read(self, addr, size):
        self.events.append(('read', addr, size))
        return super().read(addr, size)

    def write(self, addr, value):
        self.events.append(('write', addr, value))
        super().write(addr, value)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = ref.CARRIER.read_bytes()
        cls.heap = entry.checked_heap(raw)
        cls.raw = raw

    def make(self, alias=False, taken=False):
        m = Memory(); m.map(0x1000, bytes.fromhex('11223344 feff0000'))
        if not alias:
            m.map(0x2000, bytes(8))
        regs = [0] + [i * 0x1010101 for i in range(1, 32)]
        regs[13], regs[12], regs[17] = 0x1000, 0x0ffe if alias else 0x2000, 0x12345678
        regs[11], regs[14], regs[6] = 0xfffffff9, 0xffffffff, 0x12345678 if taken else 1
        return model.Machine(regs, m), m

    def test_state_order_alias_branch(self):
        for alias in (False, True):
            for taken in (False, True):
                with self.subTest(alias=alias, taken=taken):
                    s, m = self.make(alias, taken); regs, data = s.regs.copy(), m.data.copy()
                    regs[15], regs[11], regs[14] = 0x1000, 0xffff, 0x12345678
                    data.update(dict(zip(range(0x1000, 0x1004), bytes.fromhex('78563412'))))
                    data.update({0x1004: 7 if alias else 255, 0x1005: 0 if alias else 255})
                    if not alias: data.update({0x2006: 7, 0x2007: 0})
                    events = [('read', 0x1004, 2), ('write', 0x1000, bytes.fromhex('78563412')),
                              ('write', 0x1004, b'\xff\xff'),
                              ('write', 0x1004 if alias else 0x2006, b'\x07\x00'),
                              ('read', 0x1000, 4)]
                    s.run(self.heap)
                    self.assertEqual((s.regs, m.data, s.trace, m.events, s.pc),
                                     (regs, data, PCS, events, 0x200001d8 if taken else 0x200001b4))
                    self.assertEqual(len(s.regs), 32)
                    self.assertNotIn(s.pc, s.trace)

    def test_identity_evidence_mutations(self):
        evidence = json.loads((ref.ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_text(encoding='utf8'))
        self.assertEqual(sha256(self.raw).hexdigest(), evidence['firmware_sha256'])
        self.assertEqual(sha256(self.heap).hexdigest(), evidence['selected_functions'][1]['original_sha256'])
        names = ['qk.c.lhu a5, 4(a3)', 'sw a7, 0(a3)', 'addi a4, a4, 8', 'add a1, a1, a5', 'addi a1, a1, 8', 'qk.c.sh a1, 4(a3)', 'qk.c.sh a4, 6(a2)', 'mv a5, a3', 'lw a4, 0(a5)', 'beq a4, t1, 0x200001d8']
        self.assertEqual(list(model.LEDGER.items()), [(pc, bytes.fromhex(raw)) for pc, raw in EXPECTED])
        for (pc, raw_hex), name in zip(EXPECTED, names):
            raw = bytes.fromhex(raw_hex)
            row = next(x for x in evidence['selected_functions'][1]['operations'] if x['addr'] == pc)
            self.assertEqual((row['bytes'], row['size'], row['opcode'], row['source_flash_PC']), (raw.hex(), len(raw), name, 0x40380 + pc - entry.ENTRY))
            if name.startswith('qk.'): self.assertTrue(row['conditional_Xwchc'])
            for i in range(len(raw)):
                bad = bytearray(self.heap); bad[pc-entry.ENTRY+i] ^= 1
                with patch.object(model.previous, 'validate'):
                    with self.assertRaisesRegex(ValueError, 'prev merge ledger'): model.validate(bytes(bad))

    def test_faults_and_partial_backend(self):
        pcs = PCS
        for target in (pcs[0], pcs[1], pcs[5], pcs[6], pcs[8]):
            for kind in (('raise', 'short', 'long') if target in (pcs[0], pcs[8]) else ('raise', 'partial')):
                with self.subTest(target=hex(target), kind=kind):
                    s, m = self.make(); regs, data = s.regs.copy(), m.data.copy()
                    read, write = m.read, m.write
                    events = [('read', 0x1004, 2), ('write', 0x1000, bytes.fromhex('78563412')), ('write', 0x1004, b'\xff\xff'), ('write', 0x2006, b'\x07\x00'), ('read', 0x1000, 4)]
                    access = {pcs[0]: 0, pcs[1]: 1, pcs[5]: 2, pcs[6]: 3, pcs[8]: 4}[target]
                    if access >= 1: regs[15] = 0xfffe
                    if access >= 2:
                        regs[14], regs[11] = 7, 0xffff
                        data.update(dict(zip(range(0x1000, 0x1004), bytes.fromhex('78563412'))))
                    if access >= 3: data.update({0x1004: 255, 0x1005: 255})
                    if access >= 4:
                        data.update({0x2006: 7, 0x2007: 0}); regs[15] = 0x1000
                    def rd(addr, size):
                        if s.pc != target: return read(addr, size)
                        m.events.append(('read', addr, size))
                        if kind == 'raise': raise ValueError('backend')
                        return bytes(size - 1 if kind == 'short' else size + 1)
                    def wr(addr, value):
                        if s.pc != target: return write(addr, value)
                        m.events.append(('write', addr, value))
                        if kind == 'partial': m.data[addr] = value[0]
                        raise ValueError('backend')
                    m.read, m.write = rd, wr
                    if kind == 'partial':
                        event = events[access]; data[event[1]] = event[2][0]
                    with self.assertRaises(ValueError): s.run(self.heap)
                    self.assertEqual((s.regs, m.data, s.trace, m.events, s.pc), (regs, data, pcs[:pcs.index(target)], events[:access+1], target))

    def test_previous_flag_handoff(self):
        import heap_release_prev_flag as flag
        s, m = self.make(); m.data[0x1006] = m.data[0x1007] = 0
        first = flag.Machine(s.regs, m).run(self.heap)
        self.assertEqual((first.pc, first.trace), (model.START, [0x20000198, 0x2000019a]))
        second = model.Machine(first.regs, m).run(self.heap)
        self.assertEqual((second.pc, second.trace), (0x200001b4, PCS))

    def test_alignment_stops_before_backend(self):
        for base in (0x1001, 0x1002):
            s, m = self.make(); s.regs[13] = base
            with self.assertRaisesRegex(ValueError, 'unaligned read' if base == 0x1001 else 'unaligned write'):
                s.run(self.heap)
            self.assertEqual(s.pc, model.START if base == 0x1001 else 0x2000019e)
            self.assertEqual(m.events, [] if base == 0x1001 else [('read', 0x1006, 2)])

    def test_overlapping_second_store_changes_reloaded_word_and_branch(self):
        source = Path(model.__file__).read_text(encoding='utf8')
        old = "self.regs[reg] = int.from_bytes(data, 'little')"
        new = "self.regs[reg] = self.regs[17] if pc == 0x200001ae else int.from_bytes(data, 'little')"
        self.assertEqual(source.count(old), 1)
        namespace = {'__name__': 'cache_mutant'}
        exec(compile(source.replace(old, new), '<cache mutant>', 'exec'), namespace)
        for offset, reread in ((0, 0x12340007), (2, 0x00075678)):
            for sentinel in (0x12345678, reread):
                with self.subTest(offset=offset, sentinel=hex(sentinel)):
                    def run(machine):
                        original, mem = self.make()
                        original.regs[12] = 0x1000 + offset - 6
                        original.regs[6] = sentinel
                        state = machine(original.regs, mem)
                        before = mem.data.copy(); regs = state.regs.copy()
                        regs[15], regs[11], regs[14] = 0x1000, 0xffff, reread
                        before.update(dict(zip(range(0x1000, 0x1004), reread.to_bytes(4, 'little'))))
                        before.update({0x1004: 255, 0x1005: 255})
                        events = [('read', 0x1004, 2), ('write', 0x1000, bytes.fromhex('78563412')),
                                  ('write', 0x1004, b'\xff\xff'),
                                  ('write', 0x1000 + offset, b'\x07\x00'), ('read', 0x1000, 4)]
                        state.run(self.heap)
                        expected = (regs, before, PCS, events, 0x200001d8 if sentinel == reread else 0x200001b4)
                        return (state.regs, mem.data, state.trace, mem.events, state.pc), expected
                    actual, expected = run(model.Machine)
                    self.assertEqual(actual, expected)
                    mutant, expected = run(namespace['Machine'])
                    self.assertNotEqual(mutant, expected)
                    self.assertEqual(mutant[4], 0x200001d8 if sentinel == 0x12345678 else 0x200001b4)

    def test_second_halfword_store_unaligned(self):
        s, m = self.make(); s.regs[12] = 0x2001
        regs, data = s.regs.copy(), m.data.copy()
        regs[15], regs[14], regs[11] = 0xfffe, 7, 0xffff
        data.update(dict(zip(range(0x1000, 0x1004), bytes.fromhex('78563412'))))
        data.update({0x1004: 255, 0x1005: 255})
        with self.assertRaisesRegex(ValueError, 'unaligned write'): s.run(self.heap)
        self.assertEqual((s.pc, s.regs, m.data, s.trace, m.events),
                         (0x200001aa, regs, data, PCS[:6],
                          [('read', 0x1004, 2), ('write', 0x1000, bytes.fromhex('78563412')),
                           ('write', 0x1004, b'\xff\xff')]))
        self.assertEqual(len(s.regs), 32)

    def test_connection_to_next_branch(self):
        s, m = self.make(); m.map(0x20003190, (2).to_bytes(4, 'little'))
        s.run(self.heap)
        downstream = next_model.Machine(s.regs, m)
        downstream.pc = s.pc
        with patch.object(next_model.previous.Machine, 'run', return_value=downstream):
            downstream.run(self.heap)
        self.assertEqual((downstream.pc, downstream.trace, downstream.regs[13]), (0x200001c0, [0x200001b4, 0x200001b8, 0x200001bc], 2))


if __name__ == '__main__': unittest.main()
