"""Equal successor through its first control-flow boundary; offline only."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_head_step as previous
import reference_40068 as ref

START, JUMP, STOP = 0x200001d8, 0x200001dc, 0x20000122
LEDGER = {START: bytes.fromhex('b7470240'), JUMP: bytes.fromhex('99b7')}
IDENTITY = previous.IDENTITY


def decode(pc, data):
    bridge.require(pc in LEDGER and data == LEDGER[pc], 'equal tail ledger')
    if pc == START:
        w = int.from_bytes(data, 'little')
        bridge.require(w & 0x7f == 0x37, 'lui opcode')
        return ('lui', (w >> 7) & 31, w & 0xfffff000)
    return ('j', ref.cj_target(pc, int.from_bytes(data, 'little')))


def validate(heap):
    previous.validate(heap)
    for pc, raw in LEDGER.items():
        bridge.require(decode(pc, heap[pc-entry.ENTRY:pc-entry.ENTRY+len(raw)]) ==
                       ({START: ('lui', 15, 0x40024000), JUMP: ('j', STOP)}[pc]), 'equal tail decode')


class Machine(previous.Machine):
    def run(self, heap):
        validate(heap)
        super().run(heap)
        if self.pc != START:
            return self
        self.regs[15] = 0x40024000
        self.trace.append(START)
        self.pc = JUMP
        self.trace.append(JUMP)
        self.pc = STOP
        return self
