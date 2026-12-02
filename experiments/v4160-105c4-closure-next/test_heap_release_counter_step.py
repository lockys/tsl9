import json
import unittest
from hashlib import sha256
from unittest.mock import patch

import heap_release_counter_step as model
import heap_release_entry as entry
import reference_40068 as ref
import test_heap_release_loop_step as fixture
from test_heap_release_loop_step import PREFIX_TRACE, PREFIX_EVENTS, expected_regs, after_port_write


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def setup(self, flag=0x8001, counter=0):
        old, mem = fixture.Tests().setup_state(0x1000, 0xffffffff, 0x1008, 0x1008)
        mem.map(0x1006, flag.to_bytes(2, 'little'))
        if counter is not None:
            mem.map(model.COUNTER, bytes([counter]))
        return model.Machine(old.regs, mem), mem

    def test_evidence_and_identity(self):
        ops = json.loads((ref.ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_text(encoding='utf-8'))['selected_functions'][1]['operations']
        self.assertEqual(b''.join(bytes.fromhex(x['bytes']) for x in ops), model.IDENTITY)
        expected = [('lui', 12, 0x20003000), ('lbu', 14, 12, -92), ('addi', 14, 14, 1), ('sb', 14, 12, -92)]
        for (pc, data), decoded in zip(model.LEDGER.items(), expected):
            op = next(x for x in ops if x['addr'] == pc)
            self.assertEqual((op['source_flash_PC'], op['size'], bytes.fromhex(op['bytes'])), (0x40380 + pc-entry.ENTRY, len(data), data))
            self.assertEqual(model.decode(pc, data), decoded)
        for i in range(len(self.heap)):
            changed = bytearray(self.heap); changed[i] ^= 1; changed = bytes(changed)
            with self.subTest(offset=i), patch.object(entry, 'DIGEST', sha256(changed).hexdigest()):
                with self.assertRaisesRegex(ValueError, 'ledger'): model.validate(changed)
        with self.assertRaisesRegex(ValueError, 'immutable'): model.validate(bytearray(self.heap))

    def test_full_chain(self):
        tail = [0x20000140, 0x20000144, 0x20000148, 0x2000014c, 0x20000150, 0x20000154, 0x20000156, 0x20000158, 0x2000015a]
        for flag in (0, 0x8000, 0x8001, 0x8002, 0xffff):
            for counter in (0, 1, 254, 255):
                with self.subTest(flag=flag, counter=counter):
                    s, m = self.setup(flag, counter); before = m.data.copy()
                    s.run(self.heap)
                    equal = flag == 0x8001
                    regs = expected_regs(0x1000, 0xffffffff, 0x1008)
                    regs[17], regs[12], regs[14] = 0x1008, 0x20003000 if equal else flag, counter + 1 if equal else 0x8001
                    self.assertEqual(s.regs, regs)
                    self.assertEqual(s.pc, model.STOP)
                    self.assertEqual(s.trace, PREFIX_TRACE + tail + (list(model.LEDGER) if equal else []))
                    events = PREFIX_EVENTS + [('read', 0x1000, 4), ('read', 0x1006, 2)]
                    if equal: events += [('read', model.COUNTER, 1), ('write', model.COUNTER, bytes([(counter + 1) & 255]))]
                    self.assertEqual(m.events, events)
                    memory = after_port_write(before)
                    if equal: memory[model.COUNTER] = (counter + 1) & 255
                    self.assertEqual(m.data, memory)
                    self.assertNotIn(model.STOP, s.trace)

    def test_counter_faults(self):
        for kind in ('unmapped read', 'short', 'long', 'write'):
            with self.subTest(kind=kind):
                s, m = self.setup(counter=None if kind == 'unmapped read' else 255)
                read, write = m.read, m.write
                if kind in ('short', 'long'):
                    def faulty(addr, size):
                        data = read(addr, size)
                        return (data[:-1] if kind == 'short' else data + b'\0') if addr == model.COUNTER else data
                    m.read = faulty
                if kind == 'write':
                    def faulty_write(addr, data):
                        if addr == model.COUNTER:
                            m.events.append(('write', addr, bytes(data)))
                            raise ValueError('write fault')
                        return write(addr, data)
                    m.write = faulty_write
                with self.assertRaises(ValueError): s.run(self.heap)
                self.assertEqual(s.pc, model.STORE if kind == 'write' else model.LOAD)
                self.assertEqual(s.trace[-1], model.ADD if kind == 'write' else model.START)
                self.assertEqual(s.regs[12], 0x20003000)
                self.assertEqual(s.regs[14], 256 if kind == 'write' else 0x8001)
                self.assertEqual(m.events[-1], ('write', model.COUNTER, b'\0') if kind == 'write' else ('read', model.COUNTER, 1))
                if kind != 'unmapped read': self.assertEqual(m.data[model.COUNTER], 255)

    def test_word_read_width_faults_in_full_machine(self):
        cases = [(entry.PORT, 0x20000114, 1), (0x20003194, 0x2000012c, 6),
                 (0x2000318c, 0x20000134, 8), (0x1000, 0x20000140, 12)]
        for address, pc, committed in cases:
            for length in (3, 5):
                with self.subTest(address=address, length=length):
                    s, m = self.setup(counter=9)
                    before = m.data.copy()
                    read = m.read
                    def faulty(addr, size):
                        data = read(addr, size)
                        return (data[:3] if length == 3 else data + b'\x00') if addr == address else data
                    m.read = faulty
                    with self.assertRaisesRegex(ValueError, 'memory read width'):
                        s.run(self.heap)
                    self.assertEqual(s.pc, pc)
                    self.assertEqual(s.trace, PREFIX_TRACE[:committed])
                    regs = list(range(32)); regs[10] = 0x1008
                    regs[15] = 0x40024000 if pc == 0x20000114 else 0x20003000
                    if pc != 0x20000114: regs[16] = 0x12345678
                    if pc in (0x20000134, 0x20000140): regs[28] = 0x1000
                    if pc == 0x20000140:
                        regs[6], regs[13], regs[15] = 0xffffffff, 0, 0x1000
                    self.assertEqual(s.regs, regs)
                    events = {entry.PORT: [('read', entry.PORT, 4)],
                              0x20003194: PREFIX_EVENTS[:2] + [('read', 0x20003194, 4)],
                              0x2000318c: PREFIX_EVENTS[:3] + [('read', 0x2000318c, 4)],
                              0x1000: PREFIX_EVENTS + [('read', 0x1000, 4)]}
                    self.assertEqual(m.events, events[address])
                    self.assertEqual(m.data, before if address == entry.PORT else after_port_write(before))

    def test_alias_and_no_counter_touch(self):
        s, m = self.setup(counter=None)
        read, write = m.read, m.write
        def alias_read(addr, size):
            if addr == model.COUNTER:
                m.events.append(('read', addr, size)); return bytes([m.data[0x1006]])
            return read(addr, size)
        def alias_write(addr, data):
            if addr == model.COUNTER:
                m.events.append(('write', addr, bytes(data))); m.data[0x1006] = data[0]; return
            return write(addr, data)
        m.read, m.write = alias_read, alias_write
        s.run(self.heap)
        self.assertEqual(m.data[0x1006], 2)
        regs = expected_regs(0x1000, 0xffffffff, 0x1008)
        regs[17], regs[12], regs[14] = 0x1008, 0x20003000, 2
        self.assertEqual(s.regs, regs)
        self.assertEqual(s.pc, model.STOP)
        self.assertEqual(s.trace, PREFIX_TRACE + [0x20000140, 0x20000144, 0x20000148,
                         0x2000014c, 0x20000150, 0x20000154, 0x20000156,
                         0x20000158, 0x2000015a] + list(model.LEDGER))
        self.assertEqual(m.events, PREFIX_EVENTS + [('read', 0x1000, 4), ('read', 0x1006, 2),
                         ('read', model.COUNTER, 1), ('write', model.COUNTER, b'\x02')])
        for flag in (0, 0xffff):
            s, m = self.setup(flag, None); s.run(self.heap)
            self.assertFalse(any(e[1] == model.COUNTER for e in m.events))
        old, m = fixture.Tests().setup_state(0x1000, 0x1000, 1, 0x1008)
        s = model.Machine(old.regs, m).run(self.heap)
        self.assertFalse(any(e[1] == model.COUNTER for e in m.events))
        self.assertNotIn(model.START, s.trace)


if __name__ == '__main__': unittest.main()
