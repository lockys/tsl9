"""Isolated synthetic 0x19c continuation under conditional Xwchc."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_prev_flag as previous

START, BRANCH = 0x2000019c, 0x200001b0
FALLTHROUGH, TAKEN = 0x200001b4, 0x200001d8
LEDGER = dict(zip((0x2000019c, 0x2000019e, 0x200001a2, 0x200001a4,
                   0x200001a6, 0x200001a8, 0x200001aa, 0x200001ac,
                   0x200001ae, BRANCH),
                  map(bytes.fromhex, ('de22', '23a01601', '2107', 'be95', 'a105',
                                      'cea2', '7aa2', 'b687', '9843', '63046702'))))
OPS = dict(zip(LEDGER, (('lhu', 15, 13, 4), ('sw', 17, 13, 0),
    ('addi', 14, 14, 8), ('add', 11, 11, 15), ('addi', 11, 11, 8),
    ('sh', 11, 13, 4), ('sh', 14, 12, 6), ('mv', 15, 13),
    ('lw', 14, 15, 0), ('beq', 14, 6, TAKEN))))
IDENTITY = previous.IDENTITY


def decode(pc, data):
    bridge.require(pc in LEDGER and data == LEDGER[pc], 'prev merge ledger')
    return OPS[pc]


def validate(heap):
    previous.validate(heap)
    for pc, raw in LEDGER.items():
        decode(pc, heap[pc-entry.ENTRY:pc-entry.ENTRY+len(raw)])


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
            name = op[0]
            next_pc = (pc + len(LEDGER[pc])) & 0xffffffff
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
                    self.memory.write(addr, (self.regs[reg] & ((1 << (size * 8)) - 1)).to_bytes(size, 'little'))
            elif name == 'addi':
                self.regs[op[1]] = (self.regs[op[2]] + op[3]) & 0xffffffff
            elif name == 'add':
                self.regs[op[1]] = (self.regs[op[2]] + self.regs[op[3]]) & 0xffffffff
            elif name == 'mv':
                self.regs[op[1]] = self.regs[op[2]]
            elif name == 'beq':
                if self.regs[op[1]] == self.regs[op[2]]:
                    next_pc = op[3]
            else:
                raise ValueError('unknown operation')
            self.trace.append(pc)
            self.pc = next_pc
        return self
