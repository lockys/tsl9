"""Offline Xwchc-conditional continuation, stopping before either branch destination."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_xwchc_step as previous

LUI, ADD, BRANCH = 0x20000156, 0x20000158, 0x2000015a
EQUAL, DIFFERENT = 0x2000015e, 0x2000016c
LEDGER = {LUI: bytes.fromhex('2167'), ADD: bytes.fromhex('0507'),
          BRANCH: bytes.fromhex('6319e600')}


def decode(pc, data):
    if pc == LUI and data == LEDGER[LUI]:
        return ('lui', 14, 0x8000)
    if pc == ADD and data == LEDGER[ADD]:
        return ('addi', 14, 14, 1)
    if pc == BRANCH and data == LEDGER[BRANCH]:
        return ('bne', 12, 14, DIFFERENT)
    raise ValueError('flag instruction decode')


def validate(heap):
    previous.validate(heap)
    for pc, data in LEDGER.items():
        actual = heap[pc-entry.ENTRY:pc-entry.ENTRY+len(data)]
        bridge.require(actual == data, 'flag instruction ledger')
        decode(pc, actual)


class Machine(previous.Machine):
    def run(self, heap):
        validate(heap)
        super().run(heap, 'xwchc')
        if self.pc != LUI:
            return self
        while self.pc in LEDGER:
            pc = self.pc
            data = LEDGER[pc]
            op = decode(pc, heap[pc-entry.ENTRY:pc-entry.ENTRY+len(data)])
            if op[0] == 'lui':
                self.regs[op[1]] = op[2]
                next_pc = pc + len(data)
            elif op[0] == 'addi':
                self.regs[op[1]] = (self.regs[op[2]] + op[3]) & 0xffffffff
                next_pc = pc + len(data)
            else:
                next_pc = op[3] if self.regs[op[1]] != self.regs[op[2]] else pc + len(data)
            self.trace.append(pc)
            self.pc = next_pc
        return self
