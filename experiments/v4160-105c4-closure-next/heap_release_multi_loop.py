"""Budgeted synthetic execution of the candidate's local release traversal."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_bounds as bounds

START, LOAD, FIRST, SECOND = 0x2000013c, 0x20000140, 0x20000144, 0x20000148
PREV, NEXT, JUMP = 0x200001de, 0x200001e0, 0x200001e2
EXIT, FOUND = 0x200001d8, 0x2000014c
# Independent pins, not aliases of the predecessor's mutable dictionaries.
_PINS = ((START, '63fe6708'), (LOAD, '83a80700'), (FIRST, '636df508'),
         (SECOND, '63eba808'), (PREV, 'be86'), (NEXT, 'c687'), (JUMP, 'a9bf'))


def validate(heap):
    bridge.require(type(heap) is bytes, 'immutable heap required')
    entry.validate_heap(heap)
    for pc, raw in _PINS:
        expected = bytes.fromhex(raw)
        bridge.require(heap[pc-entry.ENTRY:pc-entry.ENTRY+len(expected)] == expected,
                       'multi loop ledger')


class Machine(entry.Machine):
    """Start at 0x13c with caller-supplied synthetic registers and memory.

    run budget counts retired instructions, including branches. Faulting reads do
    not retire. Memory exceptions propagate; pc, trace and registers remain
    inspectable. The supplied memory owns its events and alias/fault behavior.
    """
    def __init__(self, registers, memory):
        super().__init__(registers, bounds.CheckedMemory(memory))
        self.pc = START
        self.reason = None

    def run(self, heap, budget):
        validate(heap)
        bridge.require(type(budget) is int and budget >= 0, 'budget')
        bridge.require(self.pc in (START, LOAD, FIRST, SECOND, PREV, NEXT, JUMP, EXIT, FOUND), 'pc')
        self.reason = None
        remaining = budget
        while self.pc not in (EXIT, FOUND):
            if remaining == 0:
                self.reason = 'budget'
                return self
            pc = self.pc
            if pc == START:
                dest = EXIT if self.regs[15] >= self.regs[6] else LOAD
            elif pc == LOAD:
                addr = self.regs[15] & 0xffffffff
                bridge.require(addr % 4 == 0, 'unaligned read')
                value = self.memory.read(addr, 4)
                self.regs[17] = int.from_bytes(value, 'little')
                dest = FIRST
            elif pc == FIRST:
                dest = PREV if self.regs[10] < self.regs[15] else SECOND
            elif pc == SECOND:
                dest = PREV if self.regs[17] < self.regs[10] else FOUND
            elif pc == PREV:
                self.regs[13] = self.regs[15]
                dest = NEXT
            elif pc == NEXT:
                self.regs[15] = self.regs[17]
                dest = JUMP
            else:
                dest = START
            self.trace.append(pc)
            self.pc = dest
            remaining -= 1
        self.reason = 'bounds' if self.pc == EXIT else 'non-loop'
        return self
