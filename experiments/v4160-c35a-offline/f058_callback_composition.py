"""Bounded composition with an explicit synchronous synthetic callback, not a callee emulator."""
import writer_f058_projection as prefix
import f058_zero_return as suffix
from writer_projection import MASK, Fault


def code_from_bin(raw):
    suffix.code_from_bin(raw)  # fixed full-image SHA-256
    return {pc: raw[pc-0x8000:pc-0x8000+len(bytes.fromhex(h))]
            for pc, h in {**prefix.CODE, **suffix.CODE}.items()}


def jal(raw, pc):
    if len(raw) != 4: raise ValueError('JAL length')
    w = int.from_bytes(raw, 'little')
    if w & 127 != 0x6f: raise ValueError('not JAL')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    if imm & 0x100000: imm -= 0x200000
    return (w >> 7) & 31, (pc + imm) & MASK


class HookState:
    """Synthetic callback state; accesses share RAM and log at target PC."""
    def __init__(self, regs, mem, deny_read, deny_write, target):
        self.regs, self.mem = list(regs), mem
        self.deny_read, self.deny_write, self.target = deny_read, deny_write, target
        self.events = []

    def access(self, kind, addr, size, value=0):
        if kind not in ('read', 'write') or size not in (1, 2, 4): raise ValueError('hook access')
        addr &= MASK
        event = (kind, self.target, addr, size)
        if kind == 'write': event += (value & ((1 << (8*size))-1),)
        self.events.append(event)
        addresses = [(addr+i)&MASK for i in range(size)]
        deny = self.deny_read if kind == 'read' else self.deny_write
        if any(a not in self.mem or a in deny for a in addresses):
            raise Fault(kind, self.target, self.regs, self.mem, self.events, ())
        if kind == 'read': return sum(self.mem[a] << (8*i) for i,a in enumerate(addresses))
        for i,a in enumerate(addresses): self.mem[a] = (value >> (8*i)) & 255


def execute(code, initial, memory, hook, deny_read=(), deny_write=(), _mutant=None):
    if len(initial) != 32 or any(not isinstance(x, int) or not 0 <= x <= MASK for x in initial):
        raise ValueError('expected 32 RV32 registers')
    pc, regs, mem, events, trace = prefix.execute(code, initial, memory, deny_read, deny_write)
    if pc != 0xf098: return ('other-edge', pc, regs, mem, events, trace)
    rd, target = jal(code[pc], pc)
    if (rd, target) != (1, 0x90b0): raise ValueError('unexpected JAL')
    r = list(regs); r[1] = 0xf09c if _mutant != 'link' else 0xf098
    trace += (pc,)
    state = HookState(r, mem, deny_read, deny_write, target)
    try:
        outcome = hook(state)
    except Fault as e:
        # The live hook state is authoritative, even for a manually raised Fault.
        raise Fault(str(e), e.pc, state.regs, state.mem,
                    events + tuple(state.events), trace) from e
    mem = state.mem
    if len(state.regs) != 32 or any(not isinstance(x, int) or not 0 <= x <= MASK for x in state.regs):
        raise ValueError('invalid hook registers')
    state.regs[0] = 0
    events += tuple(state.events)
    if outcome not in ('return', 'interrupt'): raise ValueError('invalid hook outcome')
    if outcome == 'interrupt' and _mutant != 'continue':
        return ('interrupt', target, tuple(state.regs), mem, events, trace)
    try:
        pc, regs, mem, ev, tr = suffix.execute(code, state.regs, mem, deny_read, deny_write,
                                               _mutant='address' if _mutant == 'address' else None)
    except Fault as e:
        raise Fault(str(e), e.pc, e.regs, e.mem, events + e.events, trace + e.trace) from e
    return ('return', pc, regs, mem, events + ev, trace + tr)
