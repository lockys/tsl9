import json
import unittest
from hashlib import sha256
from unittest.mock import patch

import heap_release_xwchc_step as model
import heap_release_entry as entry
import heap_release_loop_step as loop
import heap_release_range_step as ranges
import reference_40068 as ref
from test_heap_release_loop_step import Tests as Fixture, PREFIX_TRACE, PREFIX_EVENTS


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.heap = entry.checked_heap(ref.CARRIER.read_bytes())

    def state(self, head=0x1000, a0=0x1008, node=0x1008):
        old, mem = Fixture().setup_state(head, 0xffffffff, a0, node)
        return model.Machine(old.regs, mem), mem

    def test_sources_and_mutation(self):
        ops = json.loads((ref.ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_text(encoding='utf-8'))['selected_functions'][1]['operations']
        op = next(o for o in ops if o['addr'] == model.PC)
        self.assertEqual((op['bytes'], op['source_flash_PC']), ('f223', 0x403c4))
        self.assertEqual(model.interpretations(bytes.fromhex(op['bytes'])), (('qk.c.lhu',12,15,6), ('c.fldsp',7,2,280)))
        model.validate(self.heap)
        with self.assertRaises(ValueError): model.validate(bytearray(self.heap))
        for i in range(2):
            changed = bytearray(self.heap); changed[model.PC-entry.ENTRY+i] ^= 1; changed = bytes(changed)
            with patch.object(entry, 'DIGEST', sha256(changed).hexdigest()):
                with self.assertRaisesRegex(ValueError, 'ledger'): model.validate(changed)

    def test_values_wrap_and_alias(self):
        for head, a0, node, value in [(0x1000,0x1008,0x1008,0), (0x1000,0x1008,0x1008,0x8000), (0x1000,0x1008,0x1008,0xffff), (0xfffffffc,0xfffffffe,0xffffffff,0x1234), (0x2000318c,0x20003194,0xffffffff,0xabcd)]:
            with self.subTest(head=head, value=value):
                s, m = self.state(head,a0,node)
                addr = (head+6) & 0xffffffff
                for i,b in enumerate(value.to_bytes(2,'little')): m.data[addr+i] = b
                before = m.data.copy()
                s.run(self.heap)
                self.assertEqual((s.pc,s.regs[12],s.regs[15],s.trace[-1]),(model.NEXT,value,head,model.PC))
                self.assertEqual(m.events[-1],('read',addr,2))
                before.update({entry.PORT+i:0 for i in range(4)})
                self.assertEqual(m.data,before)

    def test_unreached_stop_actual_chain(self):
        head = 0x1000
        moves = [loop.MOVE_PREV, loop.MOVE_NEXT, loop.JUMP]
        cases = [
            ('early tail', head, 1, 0x1010, 0x20000126,
             PREFIX_TRACE + [0x200001d8, 0x200001dc, 0x20000122],
             PREFIX_EVENTS + [('write', entry.PORT, bytes.fromhex('78563412'))]),
            ('0x144 loop', 0x2000, 1, 0x1010, 0x2000013c,
             PREFIX_TRACE + [loop.LOAD, loop.BRANCH] + moves,
             PREFIX_EVENTS + [('read', head, 4)]),
            ('0x148 loop', 0x2000, 0x1008, 0x1007, 0x2000013c,
             PREFIX_TRACE + [loop.LOAD, loop.BRANCH, ranges.SECOND] + moves,
             PREFIX_EVENTS + [('read', head, 4)]),
            ('0x150 tail', 0x2000, 0x1007, 0x1008, ranges.TAIL,
             PREFIX_TRACE + [loop.LOAD, loop.BRANCH, ranges.SECOND, ranges.ADD, ranges.COMPARE],
             PREFIX_EVENTS + [('read', head, 4)]),
        ]
        for name, limit, a0, node, pc, trace, events in cases:
            for interpretation in ('xwchc', 'standard'):
                with self.subTest(path=name, interpretation=interpretation):
                    old, memory = Fixture().setup_state(head, limit, a0, node)
                    machine = model.Machine(old.regs, memory)
                    machine.run(self.heap, interpretation)
                    self.assertEqual((machine.pc, machine.trace, machine.regs[12]), (pc, trace, 12))
                    self.assertEqual(memory.events, events)
                    self.assertFalse(any(event[0] == 'read' and event[2] == 2 for event in memory.events))
                    self.assertNotIn(model.PC, machine.trace)

    def test_standard_does_not_execute(self):
        s,m = self.state(); s.run(self.heap,'standard')
        self.assertEqual(s.pc, model.PC)
        self.assertNotIn(model.PC,s.trace)
        self.assertEqual(m.events[-1],('read',0x1000,4))

    def test_faults(self):
        for kind in ('unmapped','short','long'):
            with self.subTest(kind=kind):
                s,m = self.state(); addr=0x1006
                m.map(addr, b'\x12\x34')
                if kind == 'unmapped': del m.data[addr+1]
                if kind != 'unmapped':
                    read=m.read
                    def bad(a,n):
                        data=read(a,n)
                        return (data[:-1] if kind == 'short' else data+b'\0') if (a,n)==(addr,2) else data
                    m.read=bad
                with self.assertRaisesRegex(ValueError, 'unmapped read' if kind == 'unmapped' else 'memory read width'): s.run(self.heap)
                self.assertEqual((s.pc,s.regs[12]),(model.PC,12))
                self.assertNotIn(model.PC,s.trace)
                self.assertEqual(m.events[-1],('read',addr,2))

    def test_alignment_at_reached_stop(self):
        # Reach the boundary through the real chain, then vary the synthetic base
        # only in a controlled pre-step hook; the preceding lw requires alignment.
        s,m=self.state(); old=m.read
        def read(a,n):
            data=old(a,n)
            if (a,n)==(0x1000,4): s.regs[15]=0x1001
            return data
        m.read=read
        # Altering a5 before the comparisons changes reachability, so test via
        # direct patch of previous.run after executing the genuine prefix.
        m.read=old
        original=model.previous.Machine.run
        def stop(machine,heap):
            original(machine,heap); machine.regs[15] |= 1
            return machine
        with patch.object(model.previous.Machine,'run',stop):
            with self.assertRaisesRegex(ValueError,'unaligned read'): s.run(self.heap)
        self.assertEqual(s.pc,model.PC)
        self.assertNotIn(model.PC,s.trace)
        self.assertEqual(m.events[-1],('read',0x1000,4))


if __name__ == '__main__': unittest.main()
