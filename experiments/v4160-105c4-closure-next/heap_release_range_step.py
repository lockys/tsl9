"""Bounded offline continuation from the release-loop's second comparison."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_loop_step as loop

SECOND, ADD, COMPARE = 0x20000148, 0x2000014c, 0x20000150
FALLTHROUGH, TAIL = 0x20000154, 0x200001d8
LEDGER = {SECOND: bytes.fromhex('63eba808'), ADD: bytes.fromhex('13878700'),
          COMPARE: bytes.fromhex('6364e508')}


def decode(pc, data):
    if len(data) == 4:
        w = int.from_bytes(data, 'little')
        if w & 0x707f == 0x13:
            imm = w >> 20
            return ('addi', (w >> 7) & 31, (w >> 15) & 31,
                    imm - 4096 if imm & 2048 else imm)
    return loop.decode(pc, data)


def validate(heap):
    loop.validate(heap)
    expected = {SECOND: ('bltu', 17, 10, loop.MOVE_PREV),
                ADD: ('addi', 14, 15, 8),
                COMPARE: ('bltu', 10, 14, TAIL)}
    for pc, data in LEDGER.items():
        actual = heap[pc-entry.ENTRY:pc-entry.ENTRY+len(data)]
        bridge.require(actual == data, 'range instruction ledger')
        bridge.require(decode(pc, actual) == expected[pc], 'range decode')


class Machine(loop.Machine):
    def run(self, heap):
        validate(heap)
        super().run(heap)
        if self.pc != SECOND:
            return self
        while self.pc in (SECOND, ADD, COMPARE, loop.MOVE_PREV, loop.MOVE_NEXT, loop.JUMP):
            pc = self.pc
            ledger = LEDGER if pc in LEDGER else loop.LEDGER
            data = ledger[pc]
            off = pc - entry.ENTRY
            op = decode(pc, heap[off:off+len(data)])
            if op[0] == 'bltu':
                _, a, b, target = op
                next_pc = target if self.regs[a] < self.regs[b] else pc + 4
            elif op[0] == 'addi':
                _, rd, rs, imm = op
                self.regs[rd] = (self.regs[rs] + imm) & 0xffffffff
                next_pc = pc + 4
            elif op[0] == 'mv':
                _, rd, rs = op
                self.regs[rd] = self.regs[rs]
                next_pc = pc + 2
            else:
                next_pc = op[1]
            self.trace.append(pc)
            self.pc = next_pc
        return self
