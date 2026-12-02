"""Isolated synthetic 0x198 continuation under the conditional Xwchc profile."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_prev_branch as previous

START, BRANCH = 0x20000198, 0x2000019a
FALLTHROUGH, TAKEN = 0x2000019c, 0x200001ae
LEDGER = {START: bytes.fromhex('ea22'), BRANCH: bytes.fromhex('11e9')}
OPS = {START: ('lhu', 10, 13, 6), BRANCH: ('bnez', 10, TAKEN)}
IDENTITY = previous.IDENTITY


def decode(pc, data):
    bridge.require(pc in LEDGER and data == LEDGER[pc], 'prev flag ledger')
    return OPS[pc]


def validate(heap):
    previous.validate(heap)
    for pc, data in LEDGER.items():
        decode(pc, heap[pc-entry.ENTRY:pc-entry.ENTRY+len(data)])


class Machine(entry.Machine):
    def __init__(self, registers, memory):
        super().__init__(registers, memory)
        self.pc = START

    def run(self, heap):
        validate(heap)
        bridge.require(self.pc == START, 'isolated pc')
        while self.pc in LEDGER:
            pc = self.pc
            op = decode(pc, heap[pc-entry.ENTRY:pc-entry.ENTRY+len(LEDGER[pc])])
            next_pc = (pc + len(LEDGER[pc])) & 0xffffffff
            if op[0] == 'lhu':
                addr = (self.regs[op[2]] + op[3]) & 0xffffffff
                bridge.require(addr % 2 == 0, 'unaligned read')
                value = self.memory.read(addr, 2)
                bridge.require(len(value) == 2, 'memory read width')
                self.regs[op[1]] = int.from_bytes(value, 'little')
            elif op[0] == 'bnez':
                if self.regs[op[1]] != 0:
                    next_pc = op[2]
            else:
                raise ValueError('unknown operation')
            self.trace.append(pc)
            self.pc = next_pc
        return self
