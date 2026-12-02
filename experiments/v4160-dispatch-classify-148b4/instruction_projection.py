#!/usr/bin/env python3
"""Limited RV32/RVC instruction projection for the 148b4 classification body.

Successful ordinary halfword read/write only; alignment, traps, MMIO and
concurrent memory changes are not modeled. Code is supplied by the caller.
"""
MASK = 0xffffffff
START, STOP = 0x148b4, 0x1488e


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def run(code, args):
    sp, s0, a2, a3, a4, a5, limit, mask1, mask2, value = args
    r = [0] * 32
    for reg, v in ((2,sp),(8,s0),(12,a2),(13,a3),(14,a4),(15,a5),
                   (10,limit),(16,mask1),(17,mask2)):
        r[reg] = v & MASK
    pc = START
    reads, stores = [], []
    for _ in range(40):
        if pc == STOP:
            if len(reads) != 1 or len(stores) > 1:
                raise ValueError('unexpected memory events')
            present = int(bool(stores))
            address, val = stores[0] if stores else (0, 0)
            return [reads[0],present,address,val,r[12],r[13],r[14],r[15],pc]
        pos = pc - START
        if pos < 0 or pos + 2 > len(code):
            raise ValueError('PC outside fragment')
        h = int.from_bytes(code[pos:pos+2], 'little')
        if h & 3 != 3:
            nxt = pc + 2
            # Decode the RVC instructions present here, reject everything else.
            if h == 0x0605: r[12] = (r[12] + 1) & MASK
            elif h == 0x95a2: r[11] = (r[11] + r[8]) & MASK
            elif h in (0x0686, 0x0706, 0x0786):
                rd = (h >> 7) & 31
                r[rd] = (r[rd] << 1) & MASK
            elif h in (0x96f2, 0x9772, 0x97f2):
                rd = (h >> 7) & 31
                r[rd] = (r[rd] + r[28]) & MASK
            elif h in (0xbf4d, 0xbff9, 0xb7c1):
                imm = (((h >> 12) & 1) << 11 | ((h >> 11) & 1) << 4 |
                       ((h >> 9) & 3) << 8 | ((h >> 8) & 1) << 10 |
                       ((h >> 7) & 1) << 6 | ((h >> 6) & 1) << 7 |
                       ((h >> 3) & 7) << 1 | ((h >> 2) & 1) << 5)
                nxt = (pc + signed(imm, 12)) & MASK
            else: raise ValueError('unsupported compressed instruction')
        else:
            if pos + 4 > len(code): raise ValueError('truncated instruction')
            w = int.from_bytes(code[pos:pos+4], 'little')
            op, rd, f = w & 127, (w >> 7) & 31, (w >> 12) & 7
            rs1, rs2 = (w >> 15) & 31, (w >> 20) & 31
            imm = signed(w >> 20, 12)
            nxt = pc + 4
            if op == 0x13 and f == 0: r[rd] = (r[rs1] + imm) & MASK
            elif op == 0x13 and f == 7: r[rd] = r[rs1] & (imm & MASK)
            elif op == 0x13 and f == 1 and w >> 25 == 0: r[rd] = (r[rs1] << rs2) & MASK
            elif op == 0x33 and f == 7 and w >> 25 == 0: r[rd] = r[rs1] & r[rs2]
            elif op == 0x03 and f == 5:
                addr = (r[rs1] + imm) & MASK
                reads.append(addr); r[rd] = value & 65535
            elif op == 0x23 and f == 1:
                if len(reads) != 1 or stores:
                    raise ValueError('unexpected store ordering')
                off = signed(((w >> 25) << 5) | ((w >> 7) & 31), 12)
                stores.append(((r[rs1] + off) & MASK, r[rs2] & 65535))
            elif op == 0x63 and f in (0,6):
                off = (((w >> 31) & 1) << 12 | ((w >> 7) & 1) << 11 |
                       ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1)
                if (r[rs1] == r[rs2]) if f == 0 else (r[rs1] < r[rs2]):
                    nxt = (pc + signed(off, 13)) & MASK
            else: raise ValueError('unsupported instruction')
        r[0] = 0
        pc = nxt & MASK
    raise ValueError('instruction limit exceeded')
