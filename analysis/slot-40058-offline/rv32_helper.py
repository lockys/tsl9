"""Bounded byte-decoding RV32IMC/Xwchc interpreter for the pinned division helper.

Not a general emulator: unmapped memory, unsupported encodings and timeouts fail.
"""
import helper_reference as reference

MASK = 0xffffffff
START, END, TABLE = 0x6df1a, 0x6e2ac, 0x6e95c


def sx(x, bits):
    return x - (1 << bits) if x & (1 << (bits - 1)) else x


def run(n, d, code=None, table=None, budget=150, trace=None, edges=None):
    if not (0 <= n < 1 << 64 and 0 <= d < 1 << 64):
        raise ValueError('invalid input')
    if code is None:
        ops, table = reference.load()
        code = b''.join(bytes.fromhex(ops[pc]['bytes']) for pc in sorted(ops))
    if len(code) != END - START or table is None or len(table) != 256:
        raise ValueError('invalid memory mapping')
    r = [0] * 32
    r[10:14] = [n & MASK, n >> 32, d & MASK, d >> 32]
    pc = START
    for _ in range(budget):
        if pc & 1 or not START <= pc <= END - 2:
            raise ValueError('instruction fetch outside helper')
        if trace is not None:
            trace.add(pc)
        w = int.from_bytes(code[pc-START:pc-START+2], 'little')
        size = 2 if w & 3 != 3 else 4
        if pc + size > END:
            raise ValueError('truncated instruction')
        if size == 4:
            w = int.from_bytes(code[pc-START:pc-START+4], 'little')
        nxt, rd, result = pc + size, 0, 0
        if size == 2:
            q, f = w & 3, w >> 13
            rd, rs2 = (w >> 7) & 31, (w >> 2) & 31
            imm = sx(((w >> 2) & 31) | ((w >> 12) & 1) << 5, 6)
            if q == 0 and f == 1:  # Xwchc qk.c.lbu, conditional vendor profile
                rd, rs1 = 8 + ((w >> 2) & 7), 8 + ((w >> 7) & 7)
                offset = ((w >> 12) & 1) | (((w >> 5) & 3) << 1) | (((w >> 10) & 3) << 3)
                addr = (r[rs1] + offset) & MASK
                if not TABLE <= addr < TABLE + 256:
                    raise ValueError('unmapped byte read')
                result = table[addr - TABLE]
            elif q == 1 and f == 0 and rd: result = r[rd] + imm
            elif q == 1 and f == 2 and rd: result = imm
            elif q == 1 and f == 3 and rd not in (0, 2) and imm: result = imm << 12
            elif q == 1 and f == 5:
                off = ((w >> 12 & 1) << 11 | (w >> 11 & 1) << 4 | (w >> 9 & 3) << 8 | (w >> 8 & 1) << 10 | (w >> 7 & 1) << 6 | (w >> 6 & 1) << 7 | (w >> 3 & 7) << 1 | (w >> 2 & 1) << 5)
                nxt = pc + sx(off, 12)
                rd = 0
            elif q == 1 and f in (6, 7):
                off = ((w >> 12 & 1) << 8 | (w >> 10 & 3) << 3 | (w >> 5 & 3) << 6 | (w >> 3 & 3) << 1 | (w >> 2 & 1) << 5)
                if (r[8 + (w >> 7 & 7)] == 0) == (f == 6): nxt = pc + sx(off, 9)
                rd = 0
            elif q == 1 and f == 4 and (w >> 10 & 3) == 0 and not (w >> 12 & 1) and rs2:
                rd = 8 + (w >> 7 & 7)
                result = r[rd] >> rs2
            elif q == 1 and f == 4 and (w >> 10 & 3) == 3 and not (w >> 12 & 1):
                rd, rs2 = 8 + (w >> 7 & 7), 8 + (w >> 2 & 7)
                subop = w >> 5 & 3
                if subop == 0: result = r[rd] - r[rs2]
                elif subop == 2: result = r[rd] | r[rs2]
                elif subop == 3: result = r[rd] & r[rs2]
                else: raise ValueError('unsupported compressed ALU')
            elif q == 2 and f == 0 and rd and rs2 and not (w >> 12 & 1): result = r[rd] << rs2
            elif q == 2 and f == 4 and rd and not (w >> 12 & 1):
                if rs2: result = r[rs2]
                elif rd == 1 and r[1] == 0: return r[10], r[11]
                else: raise ValueError('unsupported indirect jump')
            elif q == 2 and f == 4 and rd and rs2 and (w >> 12 & 1): result = r[rd] + r[rs2]
            else: raise ValueError(f'unknown compressed instruction {w:04x} at {pc:x}')
        else:
            op, rd, f3, rs1, rs2, f7 = w & 127, w >> 7 & 31, w >> 12 & 7, w >> 15 & 31, w >> 20 & 31, w >> 25
            x, y = r[rs1], r[rs2]
            if op == 0x37: result = w & 0xfffff000
            elif op == 0x17: result = pc + (w & 0xfffff000)
            elif op == 0x63:
                off = ((w >> 31) << 12 | (w >> 7 & 1) << 11 | (w >> 25 & 63) << 5 | (w >> 8 & 15) << 1)
                if f3 == 0: cond = x == y
                elif f3 == 1: cond = x != y
                elif f3 == 6: cond = x < y
                elif f3 == 7: cond = x >= y
                else: raise ValueError('unsupported branch')
                if cond: nxt = pc + sx(off, 13)
                rd = 0
            elif op == 0x13:
                imm = sx(w >> 20, 12)
                if f3 == 0: result = x + imm
                elif f3 == 4: result = x ^ imm
                elif f3 == 1 and f7 == 0: result = x << rs2
                elif f3 == 5 and f7 == 0: result = x >> rs2
                else: raise ValueError('unsupported immediate')
            elif op == 0x33:
                if f7 == 0 and f3 == 0: result = x + y
                elif f7 == 0x20 and f3 == 0: result = x - y
                elif f7 == 0 and f3 == 1: result = x << (y & 31)
                elif f7 == 0 and f3 == 3: result = int(x < y)
                elif f7 == 0 and f3 == 5: result = x >> (y & 31)
                elif f7 == 0 and f3 == 6: result = x | y
                elif f7 == 0 and f3 == 7: result = x & y
                elif f7 == 1 and f3 == 0: result = x * y
                elif f7 == 1 and f3 == 5: result = x // y if y else MASK
                elif f7 == 1 and f3 == 7: result = x % y if y else x
                else: raise ValueError('unsupported register instruction')
            else: raise ValueError(f'unknown instruction {w:08x} at {pc:x}')
        if edges is not None:
            edges.add((pc, nxt & MASK))
        if rd: r[rd] = result & MASK
        pc = nxt & MASK
    raise ValueError('instruction budget exceeded')
