"""Finite RV32 projection: writer prefix, then a *manual* getter invocation."""
MASK = 0xffffffff
START, CALL, LEAF, STOP = 0xbd6e, 0xbd7a, 0xc35a, 0x7fff0000

class Fault(Exception):
    def __init__(self, reason, pc, regs, mem, events, trace):
        super().__init__(reason)
        self.pc, self.regs, self.mem = pc, tuple(regs), dict(mem)
        self.events, self.trace = tuple(events), tuple(trace)

def sx(n, bits):
    return n - (1 << bits) if n & (1 << (bits-1)) else n

def execute(writer, leaf, initial, memory, deny_write=(), deny_read=(), manual_getter=True):
    """Pause before JAL; optional external intervention calls leaf, not provider.

    Event is one architectural access (including failed attempts), not bus cycles.
    Word writes are atomic in this synthetic model. Code and RAM are separate.
    """
    regs = list(initial); regs[0] = 0
    mem = dict(memory); events = []; trace = []; pc = START; paused = False
    def fault(reason):
        raise Fault(reason, pc, regs, mem, events, trace)
    def fetch(n):
        for base, code in ((START, writer), (LEAF, leaf)):
            off = pc-base
            if 0 <= off and off+n <= len(code): return int.from_bytes(code[off:off+n], 'little')
        fault('fetch')
    def access(kind, addr, size, value=0):
        addresses = [(addr+i) & MASK for i in range(size)]
        events.append((kind, pc, addr, size, value & ((1 << (8*size))-1)) if kind == 'write' else (kind, pc, addr, size))
        denied = deny_write if kind == 'write' else deny_read
        if any(a in denied or a not in mem for a in addresses): fault(kind)
        if kind == 'write':
            for i, a in enumerate(addresses): mem[a] = (value >> (8*i)) & 255
        else: return sum(mem[a] << (8*i) for i,a in enumerate(addresses))
    for _ in range(16):
        if pc == CALL and not paused:
            if not manual_getter: return pc, tuple(regs), mem, tuple(events), tuple(trace)
            paused = True
            regs[1] = STOP  # synthetic caller; original saved RA remains in RAM
            pc = LEAF
        if paused and pc == STOP: return pc, tuple(regs), mem, tuple(events), tuple(trace)
        h = fetch(2); trace.append(pc)
        if h & 3 != 3:
            if h & 0xe003 == 0x0001 and (h >> 7) & 31:  # c.addi
                rd = (h >> 7) & 31
                imm = ((h >> 12 & 1) << 5) | ((h >> 2) & 31)
                regs[rd] = (regs[rd] + sx(imm, 6)) & MASK; pc += 2
            elif h & 0xef83 == 0x6101:  # c.addi16sp
                imm = ((h >> 12 & 1) << 9) | ((h >> 6 & 1) << 4) | ((h >> 5 & 1) << 6) | ((h >> 3 & 3) << 7) | ((h >> 2 & 1) << 5)
                regs[2] = (regs[2] + sx(imm, 10)) & MASK; pc += 2
            elif h & 0xe003 == 0xc002:  # c.swsp
                imm = ((h >> 9 & 15) << 2) | ((h >> 7 & 3) << 6)
                access('write', (regs[2]+imm)&MASK, 4, regs[(h >> 2)&31]); pc += 2
            elif h & 0xf07f == 0x8002 and (h >> 7) & 31:  # c.jr
                pc = regs[(h >> 7)&31] & ~1
            else: fault('compressed opcode')
            continue
        w = fetch(4); op = w & 127; rd = (w >> 7)&31; rs1 = (w >> 15)&31; rs2 = (w >> 20)&31; f3 = (w >> 12)&7
        if op == 0x17: value = (pc + (w & 0xfffff000)) & MASK
        elif op == 3 and f3 in (0,4):
            value = access('read', (regs[rs1]+sx(w >> 20,12))&MASK, 1)
            if f3 == 0: value = sx(value,8)&MASK
        elif op == 0x23 and f3 == 0:
            imm = (w >> 25)<<5 | (w >> 7)&31
            access('write', (regs[rs1]+sx(imm,12))&MASK, 1, regs[rs2]); rd = 0; value = 0
        else: fault('opcode')
        if rd: regs[rd] = value
        pc = (pc+4)&MASK
    fault('budget')
