"""Offline, conditional Xwchc release continuation through the byte counter."""
import heap_copy_bridge as bridge
import heap_release_entry as entry
import heap_release_flag_branch as previous

START, LOAD, ADD, STORE, STOP = (0x2000015e, 0x20000162, 0x20000166,
                                  0x20000168, 0x2000016c)
COUNTER = 0x20002fa4
LEDGER = {START: bytes.fromhex('37360020'), LOAD: bytes.fromhex('034746fa'),
          ADD: bytes.fromhex('0507'), STORE: bytes.fromhex('2302e6fa')}
# Independent identity of the complete candidate, not a digest supplied by callers.
IDENTITY = bytes.fromhex(
    'b747024003a8c72023a607200f10000001e523a607218280b737002003ae4719'
    'b737002003a3c7188146f28763fe670883a80700636df50863eba80813878700'
    '6364e508f223216705076319e60037360020034746fa05072302e6fa37360020'
    '1305c619ce237a21239307001306c6192e97420741837aa16383c70337350020'
    '03250519630df500ea2211e9de2223a016012107be95a105cea27aa2b6879843'
    '63046702b736002083a60619630ed700762399ead6234e231843a106ae96d6a3'
    '98c37e22a1077ea2b747024099b7be86c687a9bf')


def decode(pc, data):
    expected = {START: ('lui', 12, 0x20003000), LOAD: ('lbu', 14, 12, -92),
                ADD: ('addi', 14, 14, 1), STORE: ('sb', 14, 12, -92)}
    if pc not in LEDGER or data != LEDGER[pc]:
        raise ValueError('counter instruction ledger')
    return expected[pc]


def validate(heap):
    bridge.require(isinstance(heap, bytes), 'immutable heap')
    bridge.require(heap == IDENTITY, 'complete identity ledger')
    previous.validate(heap)
    for pc, data in LEDGER.items():
        bridge.require(heap[pc-entry.ENTRY:pc-entry.ENTRY+len(data)] == data,
                       'counter instruction ledger')
        decode(pc, data)


class Machine(previous.Machine):
    def run(self, heap):
        validate(heap)
        super().run(heap)
        if self.pc != START:
            return self
        while self.pc != STOP:
            pc = self.pc
            data = LEDGER[pc]
            op = decode(pc, heap[pc-entry.ENTRY:pc-entry.ENTRY+len(data)])
            if op[0] == 'lui':
                self.regs[op[1]] = op[2]
            elif op[0] == 'lbu':
                addr = (self.regs[op[2]] + op[3]) & 0xffffffff
                value = self.memory.read(addr, 1)
                bridge.require(len(value) == 1, 'memory read width')
                self.regs[op[1]] = value[0]
            elif op[0] == 'addi':
                self.regs[op[1]] = (self.regs[op[2]] + op[3]) & 0xffffffff
            else:
                addr = (self.regs[op[2]] + op[3]) & 0xffffffff
                self.memory.write(addr, bytes((self.regs[op[1]] & 0xff,)))
            self.trace.append(pc)
            self.pc = (pc + len(data)) & 0xffffffff
        return self
