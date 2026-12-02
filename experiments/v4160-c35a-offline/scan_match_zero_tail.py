"""Finite synthetic-RAM continuation of the zero-payload edge at 0x90e0."""
import hashlib

MASK = 0xffffffff
CODE = {0x90e0:'b147', 0x90e2:'b307f402', 0x90e6:'8545',
        0x90e8:'b3958500', 0x90ec:'2244', 0x90ee:'b240',
        0x90f0:'c205', 0x90f2:'03c5610a', 0x90f6:'c181',
        0x90f8:'be94', 0x90fa:'b7070400', 0x90fe:'23a20400',
        0x9102:'23a40400', 0x9106:'03a3c705', 0x910a:'9244',
        0x910c:'4101', 0x910e:'0283'}


def code_from_bin(raw):
    if len(raw) != 76800 or hashlib.sha256(raw).hexdigest() != '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667':
        raise ValueError('BIN identity')
    code = {pc: raw[pc-0x8000:pc-0x8000+len(bytes.fromhex(h))] for pc, h in CODE.items()}
    if any(code[pc] != bytes.fromhex(h) for pc, h in CODE.items()):
        raise ValueError('instruction identity')
    return code


class Fault(Exception):
    def __init__(self, reason, pc, regs, mem, events, trace):
        super().__init__(reason)
        self.pc, self.regs, self.mem = pc, tuple(regs), dict(mem)
        self.events, self.trace = tuple(events), tuple(trace)


def handoff(result):
    if len(result) != 5 or result[0] != 0x90e0 or result[1][10] != 0:
        raise ValueError('not zero-payload prefix boundary')
    return tuple(result[1]), dict(result[2])


def execute(code, initial, memory, deny_read=(), deny_write=(), _mutant=None):
    if len(initial) != 32 or any(not isinstance(x, int) or not 0 <= x <= MASK for x in initial):
        raise ValueError('expected 32 RV32 registers')
    r = list(initial); r[0] = 0; mem = dict(memory); events = []; trace = []; pc = 0x90e0
    def fault(reason):
        raise Fault(reason, pc, r, mem, events, trace)
    def access(addr, width, write=False):
        addr &= MASK; event = ('write' if write else 'read', pc, addr, width)
        if _mutant != 'late-event': events.append(event)
        addresses = [(addr+i)&MASK for i in range(width)]
        denied = deny_write if write else deny_read
        if any(a not in mem or a in denied for a in addresses):
            if _mutant == 'rollback' and pc == 0x9102:
                for i in range(4): mem[(r[9]+4+i)&MASK] = memory[(r[9]+4+i)&MASK]
            fault('write' if write else 'read')
        if _mutant == 'late-event': events.append(event)
        if write:
            for a in addresses: mem[a] = 0
            return None
        return sum(mem[a] << (8*i) for i, a in enumerate(addresses))
    for _ in CODE:
        if code.get(pc) != bytes.fromhex(CODE[pc]): fault('instruction')
        if pc == 0x910e: return pc, tuple(r), mem, tuple(events), tuple(trace)
        trace.append(pc)
        if pc == 0x90e0: r[15] = 8 if _mutant == 'stride' else 12
        elif pc == 0x90e2: r[15] = (r[8]*r[15])&MASK
        elif pc == 0x90e6: r[11] = 1
        elif pc == 0x90e8: r[11] = (r[11] << (r[8]&31))&MASK
        elif pc == 0x90ec: r[8] = access(r[2]+8,4)
        elif pc == 0x90ee: r[1] = access(r[2]+12,4)
        elif pc == 0x90f0: r[11] = (r[11]<<16)&MASK
        elif pc == 0x90f2: r[10] = access(r[3]+166,4 if _mutant == 'lbu-width' else 1)
        elif pc == 0x90f6: r[11] >>= 16
        elif pc == 0x90f8: r[9] = (r[9]+r[15])&MASK
        elif pc == 0x90fa: r[15] = 0x40000
        elif pc == 0x90fe: access(r[9]+(8 if _mutant == 'swap-stores' else 4),1 if _mutant == 'store-width' else 4,True)
        elif pc == 0x9102: access(r[9]+(4 if _mutant == 'swap-stores' else 8),4,True)
        elif pc == 0x9106: r[6] = access(r[15]+92,4)
        elif pc == 0x910a: r[9] = access(r[2]+4,4)
        elif pc == 0x910c: r[2] = (r[2]+16)&MASK
        pc += len(code[pc])
    fault('budget')
