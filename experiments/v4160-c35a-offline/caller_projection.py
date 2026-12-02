#!/usr/bin/env python3
"""Small RV32 interpreter for the c35a callsite slice, not an emulator."""
MASK = 0xffffffff
START, LEAF, STOP = 0x13484, 0xc35a, 0x13494

class Fault(Exception):
    def __init__(self, reason, pc, regs, memory, events, trace):
        super().__init__(reason)
        self.pc, self.regs = pc, tuple(regs)
        self.memory, self.events, self.trace = dict(memory), tuple(events), tuple(trace)

def sx(value, bits):
    return value - (1 << bits) if value & (1 << (bits-1)) else value

def execute(caller, leaf, initial, memory, deny_read=(), deny_write=()):
    """Run JAL through the byte prior to STOP. Fetch only mapped slices.

    RAM is a single byte-addressed dictionary; missing bytes fault on access.
    Code and RAM are separate; no self-modifying-code behavior is modeled.
    Events record attempted reads/writes, including failed attempts.
    """
    regs = list(initial); regs[0] = 0
    mem = dict(memory); events = []; trace = []; pc = START
    regions = ((START, caller), (LEAF, leaf))
    def fault(why):
        raise Fault(why, pc, regs, mem, events, trace)
    def fetch(n):
        for base, raw in regions:
            off = pc - base
            if 0 <= off and off+n <= len(raw):
                return int.from_bytes(raw[off:off+n], 'little')
        fault('fetch')
    def read(address):
        events.append(('read', pc, address))
        if address in deny_read or address not in mem: fault('read')
        return mem[address]
    def store(address, value):
        events.append(('write', pc, address, value & 255))
        if address in deny_write or address not in mem: fault('write')
        mem[address] = value & 255
    for _ in range(32):
        if pc == STOP:
            return pc, tuple(regs), mem, tuple(events), tuple(trace)
        h = fetch(2); trace.append(pc)
        if h & 3 != 3:
            if h & 0xe003 == 0x0002:  # c.slli
                rd = (h >> 7) & 31; sh = ((h >> 2) & 31) | ((h >> 7) & 32)
                if rd == 0 or sh >= 32: fault('compressed shift')
                regs[rd] = (regs[rd] << sh) & MASK; pc += 2
            elif h & 0xf003 == 0x8001 and (h >> 10) & 3 == 3 and (h >> 5) & 3 == 2 and not h & 0x1000:  # c.or
                rd = 8 + ((h >> 7) & 7); rs = 8 + ((h >> 2) & 7)
                regs[rd] |= regs[rs]; pc += 2
            elif h & 0xf07f == 0x8002 and (h >> 7) & 31:  # c.jr
                pc = regs[(h >> 7) & 31] & ~1
            else: fault('compressed opcode')
            continue
        w = fetch(4); op = w & 127; rd = (w >> 7) & 31
        rs1 = (w >> 15) & 31; rs2 = (w >> 20) & 31; f3 = (w >> 12) & 7
        nextpc = (pc + 4) & MASK
        if op == 0x6f:
            imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
            value = nextpc; nextpc = (pc + sx(imm, 21)) & MASK
        elif op in (0x17, 0x37):
            value = ((w & 0xfffff000) + (pc if op == 0x17 else 0)) & MASK
        elif op == 3 and f3 in (0, 4):
            address = (regs[rs1] + sx(w >> 20, 12)) & MASK
            value = read(address)
            if f3 == 0: value = sx(value, 8) & MASK
        elif op == 0x23 and f3 == 0:
            imm = ((w >> 25) << 5) | ((w >> 7) & 31)
            store((regs[rs1] + sx(imm, 12)) & MASK, regs[rs2]); rd = 0; value = 0
        else: fault('opcode')
        if rd: regs[rd] = value
        pc = nextpc
    fault('budget')
