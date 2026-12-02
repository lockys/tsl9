import json
import unittest
from hashlib import sha256
from unittest.mock import patch

import heap_release_restore_tail as model
import heap_release_equal_tail as previous
import heap_release_entry as entry
import reference_40068 as ref
import test_heap_release_equal_tail as equal
import test_heap_release_loop_step as fixture
from test_heap_release_loop_step import PREFIX_TRACE, PREFIX_EVENTS, expected_regs, after_port_write


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def test_evidence_and_mutations(self):
        raw = (ref.ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), equal.EVIDENCE_HASH)
        rows = json.loads(raw)['selected_functions'][1]['operations']
        for pc, encoding, source, op in ((model.START, '23a60721', 0x40392, ('sw', 16, 15, 524)),
                                          (model.RET, '8280', 0x40396, ('ret',))):
            row = next(r for r in rows if r['addr'] == pc)
            self.assertEqual((row['bytes'], row['source_flash_PC']), (encoding, source))
            self.assertEqual(model.decode(pc, bytes.fromhex(encoding)), op)
            with patch.object(previous, 'validate'):
                for i in range(len(bytes.fromhex(encoding))):
                    changed = bytearray(self.heap); changed[pc-entry.ENTRY+i] ^= 1
                    with self.assertRaisesRegex(ValueError, 'restore tail ledger'):
                        model.validate(bytes(changed))
        with patch.object(previous, 'validate'):
            pc = model.START; replacement = bytes.fromhex('23a61721')
            changed = bytearray(self.heap); changed[pc-entry.ENTRY:pc-entry.ENTRY+4] = replacement
            with patch.object(model, 'LEDGER', {**model.LEDGER, pc: replacement}):
                with self.assertRaisesRegex(ValueError, 'restore tail decode'):
                    model.validate(bytes(changed))
        with patch.object(previous, 'validate'):
            changed = bytearray(self.heap); changed[model.RET-entry.ENTRY:model.RET-entry.ENTRY+2] = b'\x02\x90'
            with patch.object(model, 'LEDGER', {**model.LEDGER, model.RET: b'\x02\x90'}):
                with self.assertRaisesRegex(ValueError, 'restore tail decode'):
                    model.validate(bytes(changed))
        changed = bytearray(self.heap); changed[-1] ^= 1
        with self.assertRaises(ValueError): model.validate(bytes(changed))

    def test_head_and_range_complete(self):
        for kind in ('head', 'range'):
            if kind == 'head':
                old, mem = equal.Tests().setup_state()
                regs = expected_regs(0x1000, 0x1008, 0x1008)
                regs[17], regs[10], regs[11], regs[12], regs[14], regs[15] = 0x1008, 0x2000319c, 0xffff, 0x2000319c, 0x1008, 0x40024000
                trace = PREFIX_TRACE + equal.LOOP_TRACE + equal.JOIN_TRACE + [0x200001ae, 0x200001b0, 0x200001d8, 0x200001dc, model.START]
                events = PREFIX_EVENTS + [('read', 0x1000, 4), ('read', 0x1006, 2), ('read', 0x1004, 2), ('read', equal.ACCOUNT, 2), ('write', 0x1006, b'\0\0'), ('write', equal.ACCOUNT, b'\x01\0'), ('read', 0x1000, 4)]
            else:
                old, mem = fixture.Tests().setup_state(0x1000, 0x2000, 0x1007, 0x1008)
                regs = expected_regs(0x1000, 0x2000, 0x1007)
                regs[17], regs[14], regs[15] = 0x1008, 0x1008, 0x40024000
                trace = PREFIX_TRACE + [0x20000140, 0x20000144, 0x20000148, 0x2000014c, 0x20000150, 0x200001d8, 0x200001dc, model.START]
                events = PREFIX_EVENTS + [('read', 0x1000, 4)]
            before = mem.data.copy(); state = model.Machine(old.regs, mem).run(self.heap)
            expected = after_port_write(before, bytes.fromhex('78563412'))
            if kind == 'head': expected.update({0x1006: 0, 0x1007: 0, equal.ACCOUNT: 1, equal.ACCOUNT+1: 0})
            self.assertEqual((state.pc, state.regs, state.trace, mem.events, mem.data),
                             (model.RET, regs, trace, events + [('write', entry.PORT, bytes.fromhex('78563412'))], expected))

    def test_other_exits_and_unequal(self):
        old, mem = fixture.Tests().setup_state(0x1000, 0x1000)
        before = mem.data.copy(); s = model.Machine(old.regs, mem).run(self.heap)
        regs = expected_regs(0x1000, 0x1000, 1); regs[15] = 0x40024000
        self.assertEqual((s.pc, s.regs, s.trace, mem.events, mem.data), (model.RET, regs, PREFIX_TRACE + [0x200001d8, 0x200001dc, model.START], PREFIX_EVENTS + [('write', entry.PORT, bytes.fromhex('78563412'))], before))
        old, mem = equal.Tests().setup_state(0xffffffff); s = model.Machine(old.regs, mem).run(self.heap)
        self.assertEqual(s.pc, 0x200001b4)
        self.assertNotIn(model.START, s.trace)
        self.assertEqual(mem.data[entry.PORT], 0)

    def test_alias_and_committed_state(self):
        address = 0x200031a0
        old, mem = fixture.Tests().setup_state(address, 0x20040000, address + 8, 0x20010000)
        mem.map(address + 4, b'\x03\0'); mem.map(address + 6, b'\0\0')
        before = mem.data.copy(); s = model.Machine(old.regs, mem).run(self.heap)
        regs = expected_regs(address, 0x20040000, address + 8)
        regs[17], regs[10], regs[11], regs[12], regs[14], regs[15] = 0x20010000, 0x2000319c, 3, 0x2000319c, 0x20040000, 0x40024000
        events = PREFIX_EVENTS + [('read', address, 4), ('read', address+6, 2), ('read', address+4, 2), ('read', equal.ACCOUNT, 2), ('write', address+6, b'\0\0'), ('write', equal.ACCOUNT, b'\x04\x20'), ('read', address, 4), ('write', entry.PORT, bytes.fromhex('78563412'))]
        expected = after_port_write(before, bytes.fromhex('78563412')); expected.update({address+6: 0, address+7: 0, equal.ACCOUNT: 4, equal.ACCOUNT+1: 0x20})
        self.assertEqual((s.pc, s.regs, s.trace, mem.events, mem.data), (model.RET, regs, PREFIX_TRACE + equal.LOOP_TRACE + equal.JOIN_TRACE + [0x200001ae, 0x200001b0, 0x200001d8, 0x200001dc, model.START], events, expected))

    def test_isolated_unaligned_restore(self):
        old, mem = equal.Tests().setup_state(); s = model.Machine(old.regs, mem)
        s.pc = model.START; s.regs[15] = 1
        regs, data = s.regs.copy(), mem.data.copy()
        with patch.object(previous.Machine, 'run', return_value=s):
            with self.assertRaisesRegex(ValueError, 'unaligned write'): s.run(self.heap)
        self.assertEqual((s.pc, s.regs, s.trace, mem.events, mem.data), (model.START, regs, [], [], data))

    def test_external_write_failure_and_partial_write(self):
        for partial in (False, True):
            old, mem = equal.Tests().setup_state(); before = mem.data.copy(); write = mem.write
            def fault(addr, data):
                if addr == entry.PORT and data != bytes(4):
                    mem.events.append(('write', addr, data))
                    if partial: mem.data[addr] = data[0]
                    raise RuntimeError('backend fault')
                write(addr, data)
            mem.write = fault; s = model.Machine(old.regs, mem)
            with self.assertRaisesRegex(RuntimeError, 'backend fault'): s.run(self.heap)
            regs = expected_regs(0x1000, 0x1008, 0x1008)
            regs[17], regs[10], regs[11], regs[12], regs[14], regs[15] = 0x1008, 0x2000319c, 0xffff, 0x2000319c, 0x1008, 0x40024000
            expected = after_port_write(before); expected.update({0x1006: 0, 0x1007: 0, equal.ACCOUNT: 1, equal.ACCOUNT+1: 0})
            if partial: expected[entry.PORT] = 0x78
            events = PREFIX_EVENTS + [('read', 0x1000, 4), ('read', 0x1006, 2), ('read', 0x1004, 2), ('read', equal.ACCOUNT, 2), ('write', 0x1006, b'\0\0'), ('write', equal.ACCOUNT, b'\x01\0'), ('read', 0x1000, 4), ('write', entry.PORT, bytes.fromhex('78563412'))]
            self.assertEqual((s.pc, s.regs, s.trace, mem.events, mem.data), (model.START, regs, PREFIX_TRACE + equal.LOOP_TRACE + equal.JOIN_TRACE + [0x200001ae, 0x200001b0, 0x200001d8, 0x200001dc], events, expected))


if __name__ == '__main__': unittest.main()
