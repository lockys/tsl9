import json
import unittest
from unittest.mock import patch

import heap_release_entry as entry
import heap_release_prev_merge as old
import heap_release_resume_prev_flag as flag
import heap_release_resume_prev_merge as model
import reference_40068 as ref
from test_heap_release_resume_prev_flag import Tests as FlagTests

PCS = [0x2000019c, 0x2000019e, 0x200001a2, 0x200001a4, 0x200001a6,
       0x200001a8, 0x200001aa, 0x200001ac, 0x200001ae, 0x200001b0]
RAWS = ['de22', '23a01601', '2107', 'be95', 'a105', 'cea2', '7aa2', 'b687', '9843', '63046702']
# Independent evidence expectations, including the absence of optional fields.
EVIDENCE = (
    (2, 'qk.c.lhu a5, 4(a3)', True, 'fld ft5, 464(sp)'),
    (4, 'sw a7, 0(a3)', None, None),
    (2, 'addi a4, a4, 8', None, None),
    (2, 'add a1, a1, a5', None, None),
    (2, 'addi a1, a1, 8', None, None),
    (2, 'qk.c.sh a1, 4(a3)', True, 'fsd fs3, 320(sp)'),
    (2, 'qk.c.sh a4, 6(a2)', True, 'fsd ft10, 256(sp)'),
    (2, 'mv a5, a3', None, None),
    (2, 'lw a4, 0(a5)', None, None),
    (4, 'beq a4, t1, 0x200001d8', None, None),
)


def expected_prefix(regs, ram, events, trace, count, alias):
    """Fixed fixture oracle; no production decode, ledger, or execution used."""
    regs, ram, events, trace = regs.copy(), ram.copy(), events.copy(), trace.copy()
    accesses = [('read', 0x1004, 2), ('write', 0x1000, b'\x78\x56\x34\x12'),
                ('write', 0x1004, b'\xff\xff'),
                ('write', 0x1000 if alias else 0x2006, b'\x07\x00'),
                ('read', 0x1000, 4)]
    if count > 0: regs[15] = 0xfffe; events.append(accesses[0])
    if count > 1:
        ram.update(zip(range(0x1000, 0x1004), b'\x78\x56\x34\x12')); events.append(accesses[1])
    if count > 2: regs[14] = 7
    if count > 3: regs[11] = 0xfff7
    if count > 4: regs[11] = 0xffff
    if count > 5:
        ram.update({0x1004: 255, 0x1005: 255}); events.append(accesses[2])
    if count > 6:
        addr = 0x1000 if alias else 0x2006
        ram.update({addr: 7, addr+1: 0}); events.append(accesses[3])
    if count > 7: regs[15] = 0x1000
    if count > 8:
        regs[14] = 0x12340007 if alias else 0x12345678; events.append(accesses[4])
    return regs, ram, events, trace + PCS[:count], accesses


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def make(self, value=0, alias=False, taken=False):
        helper = FlagTests('test_evidence')
        helper.heap = self.heap
        f, mem, _ = helper.make(value)
        f.run(self.heap, 2)
        if value:
            return f, mem
        s = f.source
        s.regs[12] = 0xffa if alias else 0x2000
        s.regs[14] = 0xffffffff
        s.regs[11] = 0xfffffff9
        s.regs[17] = 0x12345678
        s.regs[6] = (0x12340007 if alias else 0x12345678) if taken else 1
        mem.data.update(zip(range(0x1004, 0x1008), b'\xfe\xff\x00\x00'))
        if not alias: mem.data.update(zip(range(0x2000, 0x2008), bytes(8)))
        return model.Machine(f), mem

    def test_flags_cuts_oracle_and_old(self):
        f, _ = self.make(1)
        self.assertEqual((f.pc, f.reason), (model.LOAD, 'taken'))
        with self.assertRaises(ValueError): model.Machine(f)
        for alias in (False, True):
            for taken in (False, True):
                for cut in range(11):
                    with self.subTest(alias=alias, taken=taken, cut=cut):
                        m, mem = self.make(alias=alias, taken=taken)
                        self.assertIs(m.regs, m.source.regs)
                        self.assertIs(m.memory, m.source.memory)
                        self.assertIs(m.trace, m.source.trace)
                        regs, ram, trace, events = m.regs.copy(), mem.data.copy(), m.trace.copy(), mem.events.copy()
                        # Independent fixed outcome; alias overwrites the low half of the stored word.
                        word = 0x12340007 if alias else 0x12345678
                        regs[15], regs[11], regs[14] = 0x1000, 0xffff, word
                        ram.update(zip(range(0x1000, 0x1004), word.to_bytes(4, 'little')))
                        ram.update({0x1004: 255, 0x1005: 255})
                        if not alias: ram.update({0x2006: 7, 0x2007: 0})
                        expected_events = [('read', 0x1004, 2), ('write', 0x1000, bytes.fromhex('78563412')),
                                           ('write', 0x1004, b'\xff\xff'),
                                           ('write', 0x1000 if alias else 0x2006, b'\x07\x00'), ('read', 0x1000, 4)]
                        m.run(self.heap, cut)
                        self.assertEqual(m.pc, PCS[cut] if cut < 10 else (model.TAKEN if taken else model.FALLTHROUGH))
                        m.run(self.heap, 20)
                        self.assertEqual((m.regs, mem.data, m.trace, mem.events, m.pc, m.reason),
                                         (regs, ram, trace + PCS, events + expected_events,
                                          model.TAKEN if taken else model.FALLTHROUGH, 'taken' if taken else 'fallthrough'))
                        self.assertEqual(len(m.regs), 32)
                        # Compare isolated model on fresh RAM to avoid executing twice on shared state.
                        other, omem = self.make(alias=alias, taken=taken)
                        isolated = old.Machine(other.regs, omem)
                        isolated.run(self.heap)
                        self.assertEqual((isolated.regs, isolated.pc, isolated.trace), (regs, m.pc, PCS))

    def test_faults_retry(self):
        positions = {0: 0, 1: 1, 5: 2, 6: 3, 8: 4}
        for alias in (False, True):
            for index, access in positions.items():
                for kind in (('raise', 'short', 'long', 'type') if index in (0, 8) else ('raise', 'partial')):
                    with self.subTest(alias=alias, pc=hex(PCS[index]), kind=kind):
                        m, mem = self.make(alias=alias)
                        initial = (m.regs.copy(), mem.data.copy(), mem.events.copy(), m.trace.copy())
                        regs, ram, events, trace, accesses = expected_prefix(*initial, index, alias)
                        m.run(self.heap, index)
                        self.assertEqual((m.regs, mem.data, mem.events, m.trace), (regs, ram, events, trace))
                        read, write = mem.read, mem.write
                        def rd(addr, size):
                            result = read(addr, size)
                            mem.data[0x1007] = 0xa5
                            if kind == 'raise': raise RuntimeError('fault')
                            return {'short': result[:-1], 'long': result+b'x', 'type': bytearray(result)}[kind]
                        def wr(addr, value):
                            mem.events.append(('write', addr, value))
                            if kind == 'partial': mem.data[addr] = value[0]
                            raise RuntimeError('fault')
                        if index in (0, 8): mem.read = rd; ram[0x1007] = 0xa5
                        else:
                            mem.write = wr
                            if kind == 'partial': ram[accesses[access][1]] = accesses[access][2][0]
                        with self.assertRaises((RuntimeError, ValueError)): m.run(self.heap, 20)
                        self.assertEqual((m.pc, m.reason, m.regs, mem.data, mem.events, m.trace),
                                         (PCS[index], None, regs, ram, events + [accesses[access]], trace))
                        mem.read, mem.write = read, write
                        m.run(self.heap, 20)
                        final_regs, final_ram, final_events, final_trace, _ = expected_prefix(*initial, 10, alias)
                        if index in (0, 8): final_ram[0x1007] = 0xa5
                        final_events.insert(len(initial[2]) + access, accesses[access])
                        self.assertEqual((m.pc, m.reason, m.regs, mem.data, mem.events, m.trace),
                                         (model.FALLTHROUGH, 'fallthrough', final_regs, final_ram, final_events, final_trace))
                        self.assertEqual(len(m.regs), 32)

    def test_unmapped_and_unaligned_each_access(self):
        for index, access, base in ((0, 0, 13), (1, 1, 13), (5, 2, 13), (6, 3, 12), (8, 4, 15)):
            for kind in ('unmapped', 'unaligned'):
                with self.subTest(index=index, kind=kind):
                    m, mem = self.make(alias=True)
                    initial = (m.regs.copy(), mem.data.copy(), mem.events.copy(), m.trace.copy())
                    regs, ram, events, trace, accesses = expected_prefix(*initial, index, True)
                    m.run(self.heap, index)
                    if kind == 'unmapped':
                        addr = accesses[access][1]
                        saved = ram.pop(addr)
                        del mem.data[addr]
                        events.append(accesses[access])
                    else:
                        saved = regs[base]
                        regs[base] += 1
                        m.regs[base] += 1
                    with self.assertRaises(ValueError): m.run(self.heap, 20)
                    self.assertEqual((m.pc, m.reason, m.regs, mem.data, mem.events, m.trace),
                                     (PCS[index], None, regs, ram, events, trace))
                    if kind == 'unmapped': mem.data[addr] = saved
                    else: m.regs[base] = saved
                    m.run(self.heap, 20)
                    r, d, e, t, _ = expected_prefix(*initial, 10, True)
                    if kind == 'unmapped': e.insert(len(initial[2]) + access, accesses[access])
                    self.assertEqual((m.pc, m.reason, m.regs, mem.data, mem.events, m.trace),
                                     (model.FALLTHROUGH, 'fallthrough', r, d, e, t))

    def test_guards_reentry_identity_evidence(self):
        m, mem = self.make()
        with self.assertRaises(ValueError): model.Machine(m.upstream)
        for name in ('pc', 'reason', 'regs', 'memory', 'trace', 'events'):
            with self.assertRaises(AttributeError): setattr(m, name, None)
        for b in (-1, True, 1.0):
            with self.assertRaises(ValueError): m.run(self.heap, b)
        for i in range(len(self.heap)):
            bad = bytearray(self.heap); bad[i] ^= 1
            with self.assertRaises(ValueError): m.run(bytes(bad), 0)
        for pc, raw in zip(PCS, RAWS):
            bad = bytearray(self.heap); bad[pc-entry.ENTRY] ^= 1
            with patch.object(model, '_IDENTITY', bytes(bad)), patch.object(flag, 'validate'):
                with self.assertRaisesRegex(ValueError, 'ledger'): model.validate(bytes(bad))
        rows = json.loads((ref.ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_text(encoding='utf8'))['selected_functions'][1]['operations']
        for pc, raw, (size, opcode, conditional, standard) in zip(PCS, RAWS, EVIDENCE):
            row = next(x for x in rows if x['addr'] == pc)
            self.assertEqual((row['bytes'], row['size'], row['opcode'],
                              row.get('conditional_Xwchc'), row.get('standard_decoder_opcode'),
                              row['source_flash_PC']),
                             (raw, size, opcode, conditional, standard, 0x40380 + pc - 0x20000110))
            self.assertEqual('conditional_Xwchc' in row, conditional is not None)
            self.assertEqual('standard_decoder_opcode' in row, standard is not None)
        read = mem.read
        def callback(addr, size):
            value = read(addr, size)
            for fn in (lambda: m.run(self.heap, 1), lambda: m.upstream.run(self.heap, 1),
                       lambda: m.upstream.upstream.run(self.heap, 1), lambda: m.source.run(self.heap, 1),
                       lambda: model.Machine(m.upstream)):
                with self.assertRaises(ValueError): fn()
            return value
        mem.read = callback
        m.run(self.heap, 20)
        self.assertEqual(m.pc, model.FALLTHROUGH)

    def test_uncaught_reentry_each_adapter_read_and_write(self):
        for access in ('read', 'write'):
            for target in ('merge', 'flag', 'handoff', 'source', 'constructor'):
                with self.subTest(access=access, target=target):
                    m, mem = self.make(alias=True)
                    initial = (m.regs.copy(), mem.data.copy(), mem.events.copy(), m.trace.copy())
                    index = 0 if access == 'read' else 1
                    regs, ram, events, trace, accesses = expected_prefix(*initial, index, True)
                    m.run(self.heap, index)
                    read, write = mem.read, mem.write
                    def invoke():
                        {'merge': lambda: m.run(self.heap, 1),
                         'flag': lambda: m.upstream.run(self.heap, 1),
                         'handoff': lambda: m.upstream.upstream.run(self.heap, 1),
                         'source': lambda: m.source.run(self.heap, 1),
                         'constructor': lambda: model.Machine(m.upstream)}[target]()
                    def rd(addr, size):
                        result = read(addr, size)
                        mem.data[0x1007] = 0xa5
                        invoke()
                        return result
                    def wr(addr, value):
                        write(addr, value)
                        mem.data[0x1007] = 0xa5
                        invoke()
                    if access == 'read': mem.read = rd
                    else:
                        mem.write = wr
                        ram.update(zip(range(0x1000, 0x1004), b'\x78\x56\x34\x12'))
                    ram[0x1007] = 0xa5
                    with self.assertRaises(ValueError): m.run(self.heap, 20)
                    self.assertEqual((m.pc, m.reason, m.regs, mem.data, mem.events, m.trace),
                                     (PCS[index], None, regs, ram, events + [accesses[index]], trace))
                    self.assertFalse(m._running)
                    self.assertFalse(m.upstream._running)
                    self.assertFalse(m.upstream.upstream._running)
                    self.assertNotIn('run', m.source.__dict__)
                    mem.read, mem.write = read, write
                    m.run(self.heap, 20)
                    r, d, e, t, _ = expected_prefix(*initial, 10, True)
                    d[0x1007] = 0xa5
                    e.insert(len(initial[2]) + index, accesses[index])
                    self.assertEqual((m.pc, m.reason, m.regs, mem.data, mem.events, m.trace),
                                     (model.FALLTHROUGH, 'fallthrough', r, d, e, t))


if __name__ == '__main__': unittest.main()
