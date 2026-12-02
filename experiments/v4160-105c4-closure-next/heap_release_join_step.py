"""Offline conditional Xwchc continuation through the first post-join branch."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_counter_step as previous

START, BRANCH, FALLTHROUGH, TAKEN = 0x2000016c, 0x20000188, 0x2000018c, 0x200001ae
LEDGER = dict(zip((0x2000016c, 0x20000170, 0x20000174, 0x20000176,
                   0x20000178, 0x2000017c, 0x20000180, 0x20000182,
                   0x20000184, 0x20000186, BRANCH),
                  map(bytes.fromhex, ('37360020', '1305c619', 'ce23', '7a21',
                                      '23930700', '1306c619', '2e97', '4207',
                                      '4183', '7aa1', '6383c703'))))
IDENTITY = previous.IDENTITY
OPS = dict(zip(LEDGER, (('lui', 12, 0x20003000), ('addi', 10, 12, 412),
                        ('lhu', 11, 15, 4), ('lhu', 14, 10, 6),
                        ('sh', 0, 15, 6), ('addi', 12, 12, 412),
                        ('add', 14, 14, 11), ('slli', 14, 14, 16),
                        ('srli', 14, 14, 16), ('sh', 14, 10, 6),
                        ('beq', 15, 28, TAKEN))))


def decode(pc, data):
    if pc not in LEDGER or data != LEDGER[pc]:
        raise ValueError('join instruction ledger')
    return OPS[pc]


def validate(heap):
    previous.validate(heap)
    for pc, data in LEDGER.items():
        decode(pc, heap[pc-entry.ENTRY:pc-entry.ENTRY+len(data)])


class Machine(previous.Machine):
    def run(self, heap):
        validate(heap)
        super().run(heap)
        if self.pc != START:
            return self
        while self.pc in LEDGER:
            pc = self.pc
            data = LEDGER[pc]
            op = decode(pc, heap[pc-entry.ENTRY:pc-entry.ENTRY+len(data)])
            kind = op[0]
            next_pc = (pc + len(data)) & 0xffffffff
            if kind == 'lui':
                self.regs[op[1]] = op[2]
            elif kind == 'addi':
                self.regs[op[1]] = (self.regs[op[2]] + op[3]) & 0xffffffff
            elif kind == 'add':
                self.regs[op[1]] = (self.regs[op[2]] + self.regs[op[3]]) & 0xffffffff
            elif kind == 'slli':
                self.regs[op[1]] = (self.regs[op[2]] << op[3]) & 0xffffffff
            elif kind == 'srli':
                self.regs[op[1]] = self.regs[op[2]] >> op[3]
            elif kind in ('lhu', 'sh'):
                addr = (self.regs[op[2]] + op[3]) & 0xffffffff
                bridge.require(addr % 2 == 0, 'unaligned ' + ('read' if kind == 'lhu' else 'write'))
                if kind == 'lhu':
                    value = self.memory.read(addr, 2)
                    bridge.require(len(value) == 2, 'memory read width')
                    self.regs[op[1]] = int.from_bytes(value, 'little')
                else:
                    self.memory.write(addr, (self.regs[op[1]] & 0xffff).to_bytes(2, 'little'))
            else:
                if self.regs[op[1]] == self.regs[op[2]]:
                    next_pc = op[3]
            self.trace.append(pc)
            self.pc = next_pc
        return self
