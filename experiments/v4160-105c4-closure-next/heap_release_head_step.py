"""Offline conditional continuation from the release head to its next branch."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_join_step as previous

START, BRANCH, FALLTHROUGH, TAKEN = 0x200001ae, 0x200001b0, 0x200001b4, 0x200001d8
LEDGER = {START: bytes.fromhex('9843'), BRANCH: bytes.fromhex('63046702')}
IDENTITY = previous.IDENTITY
OPS = {START: ('lw', 14, 15, 0), BRANCH: ('beq', 14, 6, TAKEN)}


def decode(pc, data):
    if pc not in LEDGER or data != LEDGER[pc]:
        raise ValueError('head instruction ledger')
    return OPS[pc]


def validate(heap):
    previous.validate(heap)
    for pc, data in LEDGER.items():
        decode(pc, heap[pc-entry.ENTRY:pc-entry.ENTRY+len(data)])


class Machine(previous.Machine):
    def run(self, heap):
        validate(heap)
        super().run(heap)
        if self.pc != START:
            return self
        pc = self.pc
        op = decode(pc, heap[pc-entry.ENTRY:pc-entry.ENTRY+2])
        addr = (self.regs[op[2]] + op[3]) & 0xffffffff
        bridge.require(addr % 4 == 0, 'unaligned read')
        value = self.memory.read(addr, 4)
        bridge.require(len(value) == 4, 'memory read width')
        self.regs[op[1]] = int.from_bytes(value, 'little')
        self.trace.append(pc)
        self.pc = BRANCH
        op = decode(BRANCH, heap[BRANCH-entry.ENTRY:BRANCH-entry.ENTRY+4])
        self.pc = op[3] if self.regs[op[1]] == self.regs[op[2]] else FALLTHROUGH
        self.trace.append(BRANCH)
        return self
