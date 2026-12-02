"""Bounded offline interpreter for the original 0xc6a8..0xc776 slice.

execute(image, regs, memory, budget=256) takes the *whole* original BIN as
bytes, 32 unsigned integer registers (x0 must be zero), and a Memory instance.
It verifies the BIN SHA-256, starts at 0xc6a8, and returns (registers, target,
reason), where reason is 'ret' or 'tail'. A ret targets ra with bit 0 cleared;
a decoded no-link JAL to 0x12a08 is the only accepted external tail. The input
register sequence is not modified. A positive integer budget limits retired
instructions; invalid inputs, unsupported encodings, out-of-slice or
non-instruction-boundary fetches, and budget exhaustion raise ValueError.

Memory(initial=None) holds a sparse mapping of 32-bit addresses to bytes;
uninitialized bytes read as zero. read/write accesses always succeed, including
unaligned and wrapping accesses. Each architectural load/store appends one
(kind, address, size, value) tuple to events, in order, with little-endian
values. Initialization is not logged. Memory and events are mutated in place;
errors do not roll them back. Instruction bytes are separate from data memory.
This is only the instruction subset used here, not a general RV32IMC CPU:
no traps, MMIO, timing, interrupts, access faults, or provider execution. It
makes no claim about hardware reachability or behavior outside the slice.
"""
from hashlib import sha256

MASK = 0xffffffff
BASE = 0x8000
START = 0xc6a8
END = 0xc776
TAIL = 0x12a08
SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'


def sign(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


class Memory:
    def __init__(self, initial=None):
        self.bytes = {}
        self.events = []
        if initial is not None:
            for address, value in initial.items():
                if (type(address) is not int or not 0 <= address <= MASK or
                        type(value) is not int or not 0 <= value <= 255):
                    raise ValueError('invalid initial memory byte')
                self.bytes[address] = value

    def read(self, address, size):
        address &= MASK
        value = sum(self.bytes.get((address + i) & MASK, 0) << (8 * i)
                    for i in range(size))
        self.events.append(('read', address, size, value))
        return value

    def write(self, address, size, value):
        address &= MASK
        value &= (1 << (8 * size)) - 1
        for i in range(size):
            self.bytes[(address + i) & MASK] = (value >> (8 * i)) & 255
        self.events.append(('write', address, size, value))


def execute(image, regs, memory, budget=256):
    if not isinstance(image, bytes) or sha256(image).hexdigest() != SHA256:
        raise ValueError('original BIN hash mismatch')
    if (not isinstance(regs, (list, tuple)) or len(regs) != 32 or regs[0] != 0 or
            any(type(x) is not int or not 0 <= x <= MASK for x in regs)):
        raise ValueError('expected 32 unsigned RV32 registers with x0=0')
    if not isinstance(memory, Memory) or type(budget) is not int or budget <= 0:
        raise ValueError('invalid memory or instruction budget')
    code = image[START - BASE:END - BASE]
    # Establish legal instruction boundaries independently of branch execution.
    boundaries = set()
    off = 0
    while off < len(code):
        boundaries.add(START + off)
        if off + 2 > len(code):
            raise ValueError('truncated instruction fetch')
        h = int.from_bytes(code[off:off + 2], 'little')
        size = 4 if h & 3 == 3 else 2
        if size == 4 and h & 0x1f == 0x1f:
            raise ValueError('unsupported instruction length')
        off += size
        if off > len(code):
            raise ValueError('truncated instruction fetch')
    r = list(regs)
    pc = START
    for _ in range(budget):
        if pc not in boundaries:
            raise ValueError('malformed instruction fetch')
        off = pc - START
        h = int.from_bytes(code[off:off + 2], 'little')
        size = 4 if h & 3 == 3 else 2
        ins = int.from_bytes(code[off:off + size], 'little')
        here, pc = pc, pc + size
        rd = (ins >> 7) & 31
        if size == 4:
            op, fn = ins & 127, (ins >> 12) & 7
            rs1, rs2, f7 = (ins >> 15) & 31, (ins >> 20) & 31, ins >> 25
            imm = sign(ins >> 20, 12)
            if op == 0x13 and fn == 0:
                r[rd] = (r[rs1] + imm) & MASK
            elif op == 0x13 and fn == 7:
                r[rd] = r[rs1] & imm & MASK
            elif op == 0x13 and fn == 5 and f7 == 0:
                r[rd] = r[rs1] >> rs2
            elif op == 0x03 and fn in (2, 4):
                r[rd] = memory.read((r[rs1] + imm) & MASK, 4 if fn == 2 else 1)
            elif op == 0x23 and fn == 0:
                u = ((ins >> 25) << 5) | ((ins >> 7) & 31)
                memory.write((r[rs1] + sign(u, 12)) & MASK, 1, r[rs2])
            elif op == 0x33 and fn == 0 and f7 == 1:
                r[rd] = (r[rs1] * r[rs2]) & MASK
            elif op == 0x63 and fn in (6, 7):
                u = (((ins >> 31) << 12) | (((ins >> 7) & 1) << 11) |
                     (((ins >> 25) & 63) << 5) | (((ins >> 8) & 15) << 1))
                take = r[rs1] < r[rs2] if fn == 6 else r[rs1] >= r[rs2]
                if take:
                    pc = (here + sign(u, 13)) & MASK
            elif op == 0x6f and rd == 0:
                u = (((ins >> 31) << 20) | (((ins >> 12) & 255) << 12) |
                     (((ins >> 20) & 1) << 11) | (((ins >> 21) & 1023) << 1))
                target = (here + sign(u, 21)) & MASK
                if target == TAIL:
                    r[0] = 0
                    return r, target, 'tail'
                pc = target
            else:
                raise ValueError('unsupported 32-bit instruction')
        else:
            q, fn = ins & 3, ins >> 13
            imm = sign(((ins >> 2) & 31) | (((ins >> 12) & 1) << 5), 6)
            if q == 0 and fn == 2:  # c.lw
                base, dst = 8 + ((ins >> 7) & 7), 8 + ((ins >> 2) & 7)
                u = (((ins >> 5) & 1) << 6) | (((ins >> 10) & 7) << 3) | (((ins >> 6) & 1) << 2)
                r[dst] = memory.read((r[base] + u) & MASK, 4)
            elif q == 1 and fn == 0 and rd:  # c.addi
                r[rd] = (r[rd] + imm) & MASK
            elif q == 1 and fn == 2 and rd:  # c.li
                r[rd] = imm & MASK
            elif q == 1 and fn == 4:
                dst, sub = 8 + ((ins >> 7) & 7), (ins >> 10) & 3
                if sub == 0 and not (ins & 0x1000):  # c.srli
                    r[dst] >>= (ins >> 2) & 31
                elif sub == 2:  # c.andi
                    r[dst] &= imm & MASK
                elif sub == 3 and not (ins & 0x1000) and ((ins >> 5) & 3) == 2:  # c.or
                    r[dst] |= r[8 + ((ins >> 2) & 7)]
                else:
                    raise ValueError('unsupported compressed ALU instruction')
            elif q == 2 and fn == 0 and rd and not (ins & 0x1000):  # c.slli
                r[rd] = (r[rd] << ((ins >> 2) & 31)) & MASK
            elif q == 2 and ins & 0xf003 == 0x8002 and rd and ((ins >> 2) & 31):
                r[rd] = r[(ins >> 2) & 31]  # c.mv
            elif q == 2 and ins & 0xf003 == 0x9002 and rd and ((ins >> 2) & 31):
                r[rd] = (r[rd] + r[(ins >> 2) & 31]) & MASK  # c.add
            elif ins == 0x8082:  # c.jr ra / ret
                return r, r[1] & 0xfffffffe, 'ret'
            elif q == 1 and fn in (6, 7):  # c.beqz / c.bnez
                src = 8 + ((ins >> 7) & 7)
                u = (((ins >> 12) & 1) << 8 | ((ins >> 10) & 3) << 3 |
                     ((ins >> 5) & 3) << 6 | ((ins >> 3) & 3) << 1 |
                     ((ins >> 2) & 1) << 5)
                if (r[src] == 0) == (fn == 6):
                    pc = (here + sign(u, 9)) & MASK
            elif q == 1 and fn == 5:  # c.j
                u = (((ins >> 12) & 1) << 11 | ((ins >> 11) & 1) << 4 |
                     ((ins >> 9) & 3) << 8 | ((ins >> 8) & 1) << 10 |
                     ((ins >> 7) & 1) << 6 | ((ins >> 6) & 1) << 7 |
                     ((ins >> 3) & 7) << 1 | ((ins >> 2) & 1) << 5)
                pc = (here + sign(u, 12)) & MASK
            else:
                raise ValueError('unsupported compressed instruction')
        r[0] = 0
    raise ValueError('instruction budget exceeded')
