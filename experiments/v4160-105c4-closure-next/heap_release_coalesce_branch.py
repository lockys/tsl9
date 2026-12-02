"""Offline conditional Xwchc continuation through the next branch."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_next_branch as previous

START, BRANCH = 0x200001c0, 0x200001c2
FALLTHROUGH, TAKEN = 0x200001c4, 0x200001d8
LEDGER = {START: bytes.fromhex('7623'), BRANCH: bytes.fromhex('99ea')}
OPS = {START: ('qk.c.lhu', 13, 14, 6), BRANCH: ('bnez', 13, TAKEN)}


def decode(pc, data):
    bridge.require(pc in LEDGER and data == LEDGER[pc], 'coalesce branch ledger')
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
        addr = (self.regs[14] + 6) & 0xffffffff
        bridge.require(addr % 2 == 0, 'unaligned read')
        data = self.memory.read(addr, 2)
        bridge.require(len(data) == 2, 'memory read width')
        self.regs[13] = int.from_bytes(data, 'little')
        self.trace.append(START)
        self.pc = BRANCH
        self.pc = TAKEN if self.regs[13] != 0 else FALLTHROUGH
        self.trace.append(BRANCH)
        return self
