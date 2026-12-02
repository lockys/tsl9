"""Offline V1.31 candidate continuation through restore, stopping before RET."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_equal_tail as previous

START, RET = 0x20000122, 0x20000126
LEDGER = {START: bytes.fromhex('23a60721'), RET: bytes.fromhex('8280')}
IDENTITY = previous.IDENTITY


def decode(pc, data):
    bridge.require(pc in LEDGER and data == LEDGER[pc], 'restore tail ledger')
    if pc == RET:
        return ('ret',) if int.from_bytes(data, 'little') == 0x8082 else ('unknown',)
    w = int.from_bytes(data, 'little')
    bridge.require(w & 0x707f == 0x2023, 'store opcode')
    imm = ((w >> 25) << 5) | ((w >> 7) & 31)
    return ('sw', (w >> 20) & 31, (w >> 15) & 31,
            imm - 4096 if imm & 2048 else imm)


def validate(heap):
    previous.validate(heap)
    expected = {START: ('sw', 16, 15, 524), RET: ('ret',)}
    for pc, raw in LEDGER.items():
        off = pc - entry.ENTRY
        bridge.require(decode(pc, heap[off:off + len(raw)]) == expected[pc], 'restore tail decode')


class Machine(previous.Machine):
    def run(self, heap):
        validate(heap)
        super().run(heap)
        if self.pc != START:
            return self
        _, src, base, imm = decode(START, heap[START-entry.ENTRY:START-entry.ENTRY+4])
        addr = (self.regs[base] + imm) & 0xffffffff
        bridge.require(addr % 4 == 0, 'unaligned write')
        self.memory.write(addr, self.regs[src].to_bytes(4, 'little'))
        self.trace.append(START)
        self.pc = RET
        return self
