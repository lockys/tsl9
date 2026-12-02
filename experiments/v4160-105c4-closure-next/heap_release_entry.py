"""Offline candidate entry prefix only; no physical MMIO or target execution."""
from hashlib import sha256
import heap_copy_bridge as bridge
import reference_40068 as ref

ENTRY = 0x20000110
STOP = 0x20000120
PORT = 0x4002420c
DIGEST = 'a510cc84e9173549d7f5b68da894f5b5ba9109bcd0c2601653bbdf0f5c964c50'
# Independent instruction ledger, including the first branch, which is not executed.
LEDGER = (bytes.fromhex('b7470240'), bytes.fromhex('03a8c720'),
          bytes.fromhex('23a60720'), bytes.fromhex('0f100000'), bytes.fromhex('01e5'))


def validate_heap(heap):
    bridge.require(len(heap) == 212, 'heap length')
    pos = 0
    for instruction in LEDGER:
        bridge.require(heap[pos:pos + len(instruction)] == instruction, 'instruction ledger')
        pos += len(instruction)
    bridge.require(sha256(heap).hexdigest() == DIGEST, 'heap digest')


def checked_heap(raw):
    # bridge verifies full carrier identity, copy structure, mapping and evidence.
    mem, _ = bridge.bridge(raw)
    heap = mem.read(ENTRY, 212)
    validate_heap(heap)
    return heap


class Machine:
    """Mutable RV32 state. Memory is a synthetic byte map, never host/device memory.

    Faults leave PC at the failing instruction; prior instructions remain committed.
    Word accesses are aligned and atomic in this deliberately narrow model.
    """
    def __init__(self, registers, memory):
        bridge.require(len(registers) == 32 and all(isinstance(x, int) and 0 <= x <= 0xffffffff for x in registers), 'registers')
        bridge.require(registers[0] == 0, 'x0')
        self.regs = list(registers)
        self.memory = memory
        self.pc = ENTRY
        self.trace = []

    def run(self, heap):
        validate_heap(heap)
        bridge.require(self.pc == ENTRY, 'entry pc')
        while self.pc != STOP:
            off = self.pc - ENTRY
            ins = heap[off:off + 4]
            pc = self.pc
            if ins == LEDGER[0] and pc == ENTRY:
                self.regs[15] = 0x40024000
            elif ins == LEDGER[1] and pc == ENTRY + 4:
                addr = (self.regs[15] + 524) & 0xffffffff
                bridge.require(addr % 4 == 0, 'unaligned read')
                self.regs[16] = int.from_bytes(self.memory.read(addr, 4), 'little')
            elif ins == LEDGER[2] and pc == ENTRY + 8:
                addr = (self.regs[15] + 524) & 0xffffffff
                bridge.require(addr % 4 == 0, 'unaligned write')
                self.memory.write(addr, bytes(4))
            elif ins == LEDGER[3] and pc == ENTRY + 12:
                pass  # fence.i: no instruction cache in this synthetic model
            else:
                raise ValueError('instruction not whitelisted')
            self.trace.append(pc)
            self.pc += 4
        return self


def main():
    heap = checked_heap(ref.CARRIER.read_bytes())
    memory = bridge.Memory()
    memory.map(PORT, bytes.fromhex('78563412'))
    state = Machine([0] * 32, memory).run(heap)
    print(f'PC={state.pc:#x} a5={state.regs[15]:#x} a6={state.regs[16]:#x} port={memory.read(PORT, 4).hex()}')
    print('Stopped before first branch; synthetic memory only; conditional mapping, not boot proof.')


if __name__ == '__main__':
    main()
