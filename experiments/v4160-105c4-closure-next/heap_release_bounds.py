"""Offline bounded continuation of the nonzero release prefix, not an ISA emulator."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_nonzero_prefix as prefix

BRANCH = 0x2000013c
FALLTHROUGH = 0x20000140
TAIL = 0x200001d8
RESTORE = 0x20000122
RET = 0x20000126
# Independently pinned bytes, including both unexecuted boundary instructions.
LEDGER = {
    BRANCH: bytes.fromhex('63fe6708'),
    FALLTHROUGH: bytes.fromhex('83a80700'),
    TAIL: bytes.fromhex('b7470240'),
    TAIL + 4: bytes.fromhex('99b7'),
    RESTORE: bytes.fromhex('23a60721'),
    RET: bytes.fromhex('8280'),
}


def validate(heap):
    bridge.require(type(heap) is bytes, 'immutable heap required')
    prefix.validate(heap)
    for pc, data in LEDGER.items():
        bridge.require(heap[pc-entry.ENTRY:pc-entry.ENTRY+len(data)] == data,
                       'bounds instruction ledger')


class CheckedMemory:
    """Check read width; writes rely on the supplied memory's fault contract."""
    def __init__(self, memory):
        self.memory = memory

    def read(self, address, size):
        data = self.memory.read(address, size)
        bridge.require(isinstance(data, bytes) and len(data) == size, 'memory read width')
        return data

    def write(self, address, data):
        self.memory.write(address, data)


class Machine(prefix.Machine):
    def __init__(self, registers, memory):
        super().__init__(registers, CheckedMemory(memory))

    def run(self, heap):
        validate(heap)
        super().run(heap)
        # bleu t1,a5 is bgeu a5,t1; all registers hold RV32 values.
        taken = self.regs[6] <= self.regs[15]
        self.trace.append(BRANCH)
        self.pc = TAIL if taken else FALLTHROUGH
        if not taken:
            return self
        self.regs[15] = 0x40024000
        self.trace.append(TAIL)
        self.pc = TAIL + 4
        self.trace.append(self.pc)
        self.pc = RESTORE
        addr = (self.regs[15] + 524) & 0xffffffff
        bridge.require(addr % 4 == 0, 'unaligned write')
        self.memory.write(addr, self.regs[16].to_bytes(4, 'little'))
        self.trace.append(RESTORE)
        self.pc = RET
        return self
