"""Bounded offline model of the candidate nonzero release prefix."""
import heap_copy_bridge as bridge
import heap_release_entry as entry

BRANCH, NONZERO, STOP = 0x20000120, 0x20000128, 0x2000013c
# Include the branch at STOP, but never execute it.
LEDGER = bytes.fromhex('b737002003ae4719b737002003a3c7188146f28763fe6708')


def validate(heap):
    entry.validate_heap(heap)
    bridge.require(heap[NONZERO-entry.ENTRY:STOP-entry.ENTRY+4] == LEDGER,
                   'nonzero instruction ledger')


class Machine(entry.Machine):
    """PC and committed trace remain observable on faults; memory is synthetic."""
    def run(self, heap):
        validate(heap)
        super().run(heap)
        bridge.require(self.regs[10] != 0, 'nonzero a0 required')
        self.trace.append(BRANCH)
        self.pc = NONZERO
        while self.pc != STOP:
            pc = self.pc
            if pc in (NONZERO, NONZERO + 8):
                self.regs[15] = 0x20003000
                size = 4
            elif pc in (NONZERO + 4, NONZERO + 12):
                addr = (self.regs[15] + (404 if pc == NONZERO + 4 else 396)) & 0xffffffff
                bridge.require(addr % 4 == 0, 'unaligned read')
                value = int.from_bytes(self.memory.read(addr, 4), 'little')
                self.regs[28 if pc == NONZERO + 4 else 6] = value
                size = 4
            elif pc == NONZERO + 16:
                self.regs[13] = 0
                size = 2
            elif pc == NONZERO + 18:
                self.regs[15] = self.regs[28]
                size = 2
            else:
                raise ValueError('instruction not whitelisted')
            self.trace.append(pc)
            self.pc += size
        return self
