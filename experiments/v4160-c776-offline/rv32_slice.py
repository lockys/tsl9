"""Tiny opcode decoder for this slice only; unsupported instructions fail closed.

Not a general CPU or a trap/alignment model. Synthetic memory and instruction
fetch are separate; returns after a decoded indirect call or compressed jump.
Errors stop execution but do not roll back prior memory writes.
"""
MASK = 0xffffffff


def sign(x, width):
    return x - (1 << width) if x & (1 << (width - 1)) else x


def execute(code, start, regs, memory):
    if len(code) != 34 or start not in (0xc776, 0xc78a):
        raise ValueError('invalid slice or entry point')
    if (len(regs) != 32 or regs[0] != 0 or
            any(type(x) is not int or not 0 <= x <= MASK for x in regs)):
        raise ValueError('expected 32 unsigned RV32 registers with x0=0')
    r, pc = list(regs), start
    for _ in range(32):
        off = pc - 0xc776
        if off < 0 or off + 2 > len(code):
            raise ValueError('unmapped instruction fetch')
        ins = int.from_bytes(code[off:off+2], 'little')
        size = 4 if ins & 3 == 3 else 2
        if off + size > len(code):
            raise ValueError('truncated instruction')
        if size == 4:
            ins = int.from_bytes(code[off:off+4], 'little')
        here = pc
        pc = (pc + size) & MASK
        rd = (ins >> 7) & 31
        if size == 4:
            op, rs1, fn = ins & 127, (ins >> 15) & 31, (ins >> 12) & 7
            if op == 0x37 and rd:
                r[rd] = ins & 0xfffff000
            elif op == 0x17 and rd:
                r[rd] = (here + (ins & 0xfffff000)) & MASK
            elif op == 0x13 and fn == 0 and rd:
                r[rd] = (r[rs1] + sign(ins >> 20, 12)) & MASK
            else:
                raise ValueError('unsupported 32-bit instruction')
        else:
            q, funct = ins & 3, ins >> 13
            imm = sign(((ins >> 2) & 31) | (((ins >> 12) & 1) << 5), 6)
            if q == 0 and funct == 2:  # c.lw
                base = 8 + ((ins >> 7) & 7)
                dst = 8 + ((ins >> 2) & 7)
                u = (((ins >> 5) & 1) << 6) | (((ins >> 10) & 7) << 3) | (((ins >> 6) & 1) << 2)
                r[dst] = memory.read32((r[base] + u) & MASK) & MASK
            elif q == 1 and funct == 0 and rd:
                r[rd] = (r[rd] + imm) & MASK
            elif q == 1 and funct == 2 and rd:
                r[rd] = imm & MASK
            elif q == 2 and funct == 6:  # c.swsp
                u = (((ins >> 9) & 15) << 2) | (((ins >> 7) & 3) << 6)
                memory.write32((r[2] + u) & MASK, r[(ins >> 2) & 31])
            elif q == 2 and funct == 2 and rd:  # c.lwsp
                u = (((ins >> 12) & 1) << 5) | (((ins >> 4) & 7) << 2) | (((ins >> 2) & 3) << 6)
                r[rd] = memory.read32((r[2] + u) & MASK) & MASK
            elif q == 2 and ins & 0xf003 == 0x8002 and rd and ((ins >> 2) & 31):
                r[rd] = r[(ins >> 2) & 31]
            elif q == 2 and ins & 0xf07f == 0x9002 and rd:  # c.jalr
                target = r[rd] & 0xfffffffe
                r[1] = pc
                return r, target, 'jalr'
            elif q == 1 and funct == 5:  # c.j
                u = (((ins >> 12) & 1) << 11 | ((ins >> 11) & 1) << 4 |
                     ((ins >> 9) & 3) << 8 | ((ins >> 8) & 1) << 10 |
                     ((ins >> 7) & 1) << 6 | ((ins >> 6) & 1) << 7 |
                     ((ins >> 3) & 7) << 1 | ((ins >> 2) & 1) << 5)
                return r, (here + sign(u, 12)) & MASK, 'jump'
            else:
                raise ValueError('unsupported compressed instruction')
        r[0] = 0
    raise ValueError('instruction budget exceeded')
