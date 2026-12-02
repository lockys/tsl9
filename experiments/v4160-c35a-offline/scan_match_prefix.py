"""Bounded 90cc continuation; caller supplies the missing registers at handoff."""
import hashlib

MASK = 0xffffffff
CODE = {0x90cc:'b147', 0x90ce:'b307f402', 0x90d2:'a697',
        0x90d4:'8847', 0x90d6:'09c5', 0x90d8:'b7070400',
        0x90dc:'bc57', 0x90de:'8297'}


def code_from_bin(raw):
    if len(raw) != 76800 or hashlib.sha256(raw).hexdigest() != '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667':
        raise ValueError('BIN identity')
    code = {pc: raw[pc-0x8000:pc-0x8000+len(bytes.fromhex(h))] for pc,h in CODE.items()}
    if any(code[pc] != bytes.fromhex(h) for pc,h in CODE.items()):
        raise ValueError('instruction identity')
    return code


class Fault(Exception):
    def __init__(self, reason, pc, regs, mem, events, trace):
        super().__init__(reason)
        self.pc, self.regs, self.mem = pc, tuple(regs), dict(mem)
        self.events, self.trace = tuple(events), tuple(trace)


def handoff(scan_result, full_regs):
    """Overlay the partial scan state onto explicitly supplied RV32 registers.

    Return registers and RAM, not a claim that the supplied values were observed.
    """
    if scan_result[0] != 'scan-boundary' or scan_result[1][0] != 0x90cc:
        raise ValueError('not a matching scan boundary')
    if len(full_regs) != 32 or any(not isinstance(x, int) or not 0 <= x <= MASK for x in full_regs):
        raise ValueError('expected 32 RV32 registers')
    r = list(full_regs)
    for index, value in zip((2,1,8,9,10,14,15), scan_result[1][1:]):
        r[index] = value
    # The matching 90c6 load writes a3; subsequent scan instructions do not
    # change it before reaching 90cc.  Its value equals the matched a0.
    r[13] = r[10]
    r[0] = 0
    return tuple(r), dict(scan_result[2])


def execute(code, initial, memory, deny_read=(), _mutant=None):
    if len(initial) != 32 or any(not isinstance(x, int) or not 0 <= x <= MASK for x in initial):
        raise ValueError('expected 32 RV32 registers')
    r=list(initial); r[0]=0; mem=dict(memory); events=[]; trace=[]; pc=0x90cc
    def fault(reason): raise Fault(reason, pc, r, mem, events, trace)
    def load(addr):
        addr &= MASK; events.append(('read',pc,addr,4))
        addresses=[(addr+i)&MASK for i in range(4)]
        if any(a not in mem or a in deny_read for a in addresses): fault('read')
        return sum(mem[a] << (8*i) for i,a in enumerate(addresses))
    for _ in range(9):
        if code.get(pc) != bytes.fromhex(CODE[pc]): fault('instruction')
        if pc == 0x90de: return pc, tuple(r), mem, tuple(events), tuple(trace)
        trace.append(pc)
        if pc == 0x90cc: r[15] = 12 if _mutant != 'stride' else 8
        elif pc == 0x90ce: r[15] = (r[8] * r[15]) & MASK
        elif pc == 0x90d2: r[15] = (r[15] + r[9]) & MASK
        elif pc == 0x90d4: r[10] = load(r[15] + (4 if _mutant == 'offset' else 8))
        elif pc == 0x90d6:
            if (r[10] == 0) != (_mutant == 'branch'):
                return 0x90e0, tuple(r), mem, tuple(events), tuple(trace)
        elif pc == 0x90d8: r[15] = 0x40000
        elif pc == 0x90dc: r[15] = load(r[15] + 104)
        pc += len(code[pc])
    fault('budget')
