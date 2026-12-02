"""Offline candidate continuation of the unequal head successor, through BEQ."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_restore_tail as previous

START, LOAD, BRANCH = 0x200001b4, 0x200001b8, 0x200001bc
FALLTHROUGH, TAKEN = 0x200001c0, 0x200001d8
LEDGER = {START: bytes.fromhex('b7360020'), LOAD: bytes.fromhex('83a60619'),
          BRANCH: bytes.fromhex('630ed700')}
IDENTITY = previous.IDENTITY
OPS = {START: ('lui', 13, 0x20003000), LOAD: ('lw', 13, 13, 400),
       BRANCH: ('beq', 14, 13, TAKEN)}


def decode(pc, data):
    bridge.require(pc in LEDGER and data == LEDGER[pc], 'next branch ledger')
    return OPS[pc]


def validate(heap):
    previous.validate(heap)
    for pc, raw in LEDGER.items():
        decode(pc, heap[pc-entry.ENTRY:pc-entry.ENTRY+len(raw)])


class Machine(previous.Machine):
    def run(self, heap):
        validate(heap)
        super().run(heap)
        if self.pc != START:
            return self
        self.regs[13] = 0x20003000
        self.trace.append(START)
        self.pc = LOAD
        addr = (self.regs[13] + 400) & 0xffffffff
        bridge.require(addr % 4 == 0, 'unaligned read')
        value = self.memory.read(addr, 4)
        bridge.require(len(value) == 4, 'memory read width')
        self.regs[13] = int.from_bytes(value, 'little')
        self.trace.append(LOAD)
        self.pc = BRANCH
        self.pc = TAKEN if self.regs[14] == self.regs[13] else FALLTHROUGH
        self.trace.append(BRANCH)
        return self
