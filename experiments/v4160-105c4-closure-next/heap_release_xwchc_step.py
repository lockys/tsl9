"""Conditional single Xwchc step after the existing bounded release chain."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_range_step as previous

PC, NEXT = 0x20000154, 0x20000156
LEDGER = bytes.fromhex('f223')


def interpretations(data):
    bridge.require(len(data) == 2, 'instruction width')
    w = int.from_bytes(data, 'little')
    bridge.require(w == 0x23f2, 'xwchc instruction ledger')
    # Xwchc register and immediate bit mapping, as in the local derivation.
    imm = ((w >> 5) & 3) * 2 | ((w >> 10) & 7) * 8
    xwchc = ('qk.c.lhu', 8 + ((w >> 2) & 7), 8 + ((w >> 7) & 7), imm)
    # RISC-V C.FLDSP: uimm[5]=inst[12], [4:3]=inst[6:5], [8:6]=inst[4:2].
    offset = ((w >> 12) & 1) << 5 | ((w >> 5) & 3) << 3 | ((w >> 2) & 7) << 6
    bridge.require(w & 0xe003 == 0x2002, 'standard encoding')
    return xwchc, ('c.fldsp', (w >> 7) & 31, 2, offset)


def validate(heap):
    previous.validate(heap)
    bridge.require(isinstance(heap, bytes), 'immutable heap')
    data = heap[PC-entry.ENTRY:PC-entry.ENTRY+2]
    bridge.require(data == LEDGER, 'xwchc instruction ledger')
    bridge.require(interpretations(data) == (('qk.c.lhu', 12, 15, 6), ('c.fldsp', 7, 2, 280)), 'instruction decode')


class Machine(previous.Machine):
    def run(self, heap, interpretation='xwchc'):
        validate(heap)
        bridge.require(interpretation in ('xwchc', 'standard'), 'interpretation')
        super().run(heap)
        if self.pc != PC or interpretation == 'standard':
            return self
        addr = (self.regs[15] + 6) & 0xffffffff
        bridge.require(addr % 2 == 0, 'unaligned read')
        data = self.memory.read(addr, 2)
        bridge.require(len(data) == 2, 'memory read width')
        self.regs[12] = int.from_bytes(data, 'little')
        self.trace.append(PC)
        self.pc = NEXT
        return self
