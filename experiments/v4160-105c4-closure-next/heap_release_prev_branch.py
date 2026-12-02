"""Isolated synthetic continuation at join fallthrough; not an entry reachability claim."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_join_step as previous

START, LOAD, BRANCH = 0x2000018c, 0x20000190, 0x20000194
FALLTHROUGH, TAKEN = 0x20000198, 0x200001ae
LEDGER = {START: bytes.fromhex('37350020'), LOAD: bytes.fromhex('03250519'),
          BRANCH: bytes.fromhex('630df500')}
OPS = {START: ('lui', 10, 0x20003000), LOAD: ('lw', 10, 10, 400),
       BRANCH: ('beq', 10, 15, TAKEN)}
IDENTITY = previous.IDENTITY


def decode(pc, data):
    bridge.require(pc in LEDGER and data == LEDGER[pc], 'prev branch ledger')
    return OPS[pc]


def validate(heap):
    previous.validate(heap)
    for pc, data in LEDGER.items():
        decode(pc, heap[pc-entry.ENTRY:pc-entry.ENTRY+len(data)])


class Machine(entry.Machine):
    """Registers and memory are supplied at 0x18c, not obtained from entry."""
    def __init__(self, registers, memory):
        super().__init__(registers, memory)
        self.pc = START

    def run(self, heap):
        validate(heap)
        bridge.require(self.pc == START, 'isolated pc')
        while self.pc in LEDGER:
            pc = self.pc
            op = decode(pc, heap[pc-entry.ENTRY:pc-entry.ENTRY+len(LEDGER[pc])])
            kind = op[0]
            next_pc = (pc + len(LEDGER[pc])) & 0xffffffff
            if kind == 'lui':
                self.regs[op[1]] = op[2]
            elif kind == 'lw':
                addr = (self.regs[op[2]] + op[3]) & 0xffffffff
                bridge.require(addr % 4 == 0, 'unaligned read')
                value = self.memory.read(addr, 4)
                bridge.require(len(value) == 4, 'memory read width')
                self.regs[op[1]] = int.from_bytes(value, 'little')
            elif kind == 'beq':
                if self.regs[op[1]] == self.regs[op[2]]:
                    next_pc = op[3]
            else:
                raise ValueError('unknown operation')
            self.trace.append(pc)
            self.pc = next_pc
        return self
