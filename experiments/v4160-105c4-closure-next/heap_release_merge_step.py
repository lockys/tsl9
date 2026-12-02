"""Conditional Xwchc merge path, through the next unconditional jump."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_coalesce_branch as previous

START, STOP = 0x200001c4, 0x20000122
LEDGER = dict(zip(range(START, 0x200001d8, 2), map(bytes.fromhex,
    ('d623', '4e23', '1843', 'a106', 'ae96', 'd6a3', '98c3', '7e22', 'a107', '7ea2'))))
LEDGER.update({0x200001d8: bytes.fromhex('b7470240'), 0x200001dc: bytes.fromhex('99b7')})
OPS = dict(zip(LEDGER, (('lhu', 13, 15, 4), ('lhu', 11, 14, 4),
    ('lw', 14, 14, 0), ('addi', 13, 13, 8), ('add', 13, 13, 11),
    ('sh', 13, 15, 4), ('sw', 14, 15, 0), ('lhu', 15, 12, 6),
    ('addi', 15, 15, 8), ('sh', 15, 12, 6), ('lui', 15, 0x40024000),
    ('j', STOP))))


def decode(pc, data):
    bridge.require(pc in LEDGER and data == LEDGER[pc], 'merge ledger')
    return OPS[pc]


def validate(heap):
    previous.validate(heap)
    for pc, raw in LEDGER.items():
        decode(pc, heap[pc-entry.ENTRY:pc-entry.ENTRY+len(raw)])


class Machine(previous.Machine):
    def run(self, heap):
        validate(heap)
        super().run(heap)
        if self.pc != START:
            return self
        while self.pc != STOP:
            pc = self.pc
            op = decode(pc, heap[pc-entry.ENTRY:pc-entry.ENTRY+len(LEDGER[pc])])
            name = op[0]
            if name in ('lhu', 'lw', 'sh', 'sw'):
                _, reg, base, offset = op
                size = 2 if name in ('lhu', 'sh') else 4
                addr = (self.regs[base] + offset) & 0xffffffff
                reading = name in ('lhu', 'lw')
                bridge.require(addr % size == 0, 'unaligned read' if reading else 'unaligned write')
                if reading:
                    data = self.memory.read(addr, size)
                    bridge.require(len(data) == size, 'memory read width')
                    self.regs[reg] = int.from_bytes(data, 'little')
                else:
                    self.memory.write(addr, (self.regs[reg] & ((1 << (8 * size)) - 1)).to_bytes(size, 'little'))
            elif name == 'addi':
                self.regs[op[1]] = (self.regs[op[2]] + op[3]) & 0xffffffff
            elif name == 'add':
                self.regs[op[1]] = (self.regs[op[2]] + self.regs[op[3]]) & 0xffffffff
            elif name == 'lui':
                self.regs[op[1]] = op[2]
            self.trace.append(pc)
            self.pc = op[1] if name == 'j' else pc + len(LEDGER[pc])
        return self
