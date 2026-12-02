"""One offline candidate release-loop step, starting at the release entry."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_bounds as bounds

LOAD, BRANCH, NEXT = 0x20000140, 0x20000144, 0x20000148
MOVE_PREV, MOVE_NEXT, JUMP = 0x200001de, 0x200001e0, 0x200001e2
LEDGER = {LOAD: bytes.fromhex('83a80700'), BRANCH: bytes.fromhex('636df508'),
          NEXT: bytes.fromhex('63eba808'), MOVE_PREV: bytes.fromhex('be86'),
          MOVE_NEXT: bytes.fromhex('c687'), JUMP: bytes.fromhex('a9bf')}


def decode(pc, data):
    """Decode only the RV32I/C forms required by this bounded path."""
    w = int.from_bytes(data, 'little')
    if len(data) == 4 and w & 0x7f == 3 and (w >> 12) & 7 == 2:
        imm = w >> 20
        return ('lw', (w >> 7) & 31, (w >> 15) & 31, imm - 4096 if imm & 2048 else imm)
    if len(data) == 4 and w & 0x7f == 0x63 and (w >> 12) & 7 == 6:
        imm = ((w >> 31) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 63) << 5) | (((w >> 8) & 15) << 1)
        return ('bltu', (w >> 15) & 31, (w >> 20) & 31, pc + (imm - 8192 if imm & 4096 else imm))
    if len(data) == 2 and w & 0xf003 == 0x8002 and (w >> 12) & 1 == 0 and (w >> 7) & 31 and (w >> 2) & 31:
        return ('mv', (w >> 7) & 31, (w >> 2) & 31)
    if len(data) == 2 and w & 0xe003 == 0xa001:
        imm = (((w >> 12) & 1) << 11 | ((w >> 11) & 1) << 4 | ((w >> 9) & 3) << 8 | ((w >> 8) & 1) << 10 | ((w >> 7) & 1) << 6 | ((w >> 6) & 1) << 7 | ((w >> 3) & 7) << 1 | ((w >> 2) & 1) << 5)
        return ('j', pc + (imm - 4096 if imm & 2048 else imm))
    raise ValueError('unsupported instruction')


def validate(heap):
    bounds.validate(heap)
    for pc, data in LEDGER.items():
        bridge.require(heap[pc-entry.ENTRY:pc-entry.ENTRY+len(data)] == data, 'loop instruction ledger')
    expected = {LOAD: ('lw', 17, 15, 0), BRANCH: ('bltu', 10, 15, MOVE_PREV),
                NEXT: ('bltu', 17, 10, MOVE_PREV), MOVE_PREV: ('mv', 13, 15),
                MOVE_NEXT: ('mv', 15, 17), JUMP: ('j', bounds.BRANCH)}
    for pc, data in LEDGER.items():
        off = pc - entry.ENTRY
        bridge.require(decode(pc, heap[off:off+len(data)]) == expected[pc], 'loop decode')


class Machine(bounds.Machine):
    def run(self, heap):
        validate(heap)
        super().run(heap)
        if self.pc != LOAD:
            return self
        while self.pc in (LOAD, BRANCH, MOVE_PREV, MOVE_NEXT, JUMP):
            pc = self.pc
            data = LEDGER[pc]
            off = pc - entry.ENTRY
            op = decode(pc, heap[off:off+len(data)])
            if op[0] == 'lw':
                _, rd, rs, imm = op
                addr = (self.regs[rs] + imm) & 0xffffffff
                bridge.require(addr % 4 == 0, 'unaligned read')
                self.regs[rd] = int.from_bytes(self.memory.read(addr, 4), 'little')
                next_pc = pc + 4
            elif op[0] == 'bltu':
                _, rs1, rs2, target = op
                next_pc = target if self.regs[rs1] < self.regs[rs2] else pc + 4
            elif op[0] == 'mv':
                _, rd, rs = op
                self.regs[rd] = self.regs[rs]
                next_pc = pc + 2
            else:
                next_pc = op[1]
            self.trace.append(pc)
            self.pc = next_pc
        return self
