"""Pinned offline RV32 writer slice; no device access or general emulation."""
import hashlib
from pathlib import Path

BIN = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, START, END, DEST = 0x8000, 0xb340, 0xb372, 0x2000bef6
MASK = 0xffffffff


def sx(x, bits):
    return x - (1 << bits) if x & (1 << (bits - 1)) else x


def decode(data):
    """Field-decode every instruction in [START, END); reject deviations."""
    expected = [
        (0xb340, 'lbu', 14, 10, 6), (0xb344, 'lbu', 15, 10, 7),
        (0xb348, 'srli', 14, 14, 6), (0xb34a, 'slli', 15, 15, 2),
        (0xb34c, 'or', 14, 14, 15), (0xb34e, 'lbu', 15, 10, 8),
        (0xb352, 'andi', 15, 15, 1), (0xb354, 'slli', 15, 15, 10),
        (0xb356, 'or', 15, 15, 14), (0xb358, 'auipc', 14, 0x20001000),
        (0xb35c, 'lhu', 14, 14, -1122), (0xb360, 'beq', 14, 15, 0xb370),
        (0xb364, 'auipc', 14, 0x20001000), (0xb368, 'sh', 15, 14, -1134),
        (0xb36c, 'jal', 0, 0x13c4e), (0xb370, 'ret', 1)]
    result = []
    for want in expected:
        pc, kind = want[:2]
        size = 2 if kind in ('srli', 'slli', 'or', 'andi', 'ret') else 4
        off = pc - BASE
        if off < 0 or off + size > len(data):
            raise ValueError('truncated instruction')
        w = int.from_bytes(data[off:off + size], 'little')
        op, rd, f3, rs1, rs2 = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31
        got = None
        if kind in ('lbu', 'lhu') and op == 3 and f3 == {'lbu': 4, 'lhu': 5}[kind]:
            got = (pc, kind, rd, rs1, sx(w >> 20, 12))
        elif kind == 'auipc' and op == 0x17:
            got = (pc, kind, rd, w & 0xfffff000)
        elif kind == 'sh' and op == 0x23 and f3 == 1:
            got = (pc, kind, rs2, rs1, sx((w >> 25 << 5) | (w >> 7 & 31), 12))
        elif kind == 'beq' and op == 0x63 and f3 == 0:
            imm = (w >> 31 << 12) | ((w >> 7 & 1) << 11) | ((w >> 25 & 63) << 5) | ((w >> 8 & 15) << 1)
            got = (pc, kind, rs1, rs2, (pc + sx(imm, 13)) & MASK)
        elif kind == 'jal' and op == 0x6f:
            imm = (w >> 31 << 20) | ((w >> 12 & 255) << 12) | ((w >> 20 & 1) << 11) | ((w >> 21 & 1023) << 1)
            got = (pc, kind, rd, (pc + sx(imm, 21)) & MASK)
        elif kind == 'ret' and w & 0xf07f == 0x8002:
            got = (pc, kind, (w >> 7) & 31)
        elif kind == 'slli' and w & 0xe003 == 2:
            r = w >> 7 & 31
            got = (pc, kind, r, r, ((w >> 12 & 1) << 5) | (w >> 2 & 31))
        elif kind in ('srli', 'andi') and w & 0xec03 == {'srli': 0x8001, 'andi': 0x8801}[kind]:
            r = 8 + (w >> 7 & 7)
            imm = ((w >> 12 & 1) << 5) | (w >> 2 & 31)
            got = (pc, kind, r, r, sx(imm, 6) if kind == 'andi' else imm)
        elif kind == 'or' and w & 0xfc63 == 0x8c41:
            r = 8 + (w >> 7 & 7)
            got = (pc, kind, r, r, 8 + (w >> 2 & 7))
        if got != want:
            raise ValueError('unexpected instruction at %#x: %r' % (pc, got))
        result.append(got)
    return result


def inspect(data):
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('BIN identity mismatch')
    return decode(data)


def run(code, memory, a0, ra):
    """Execute validated tuples against a copied, fully supplied byte map."""
    if not 0 <= a0 <= MASK or not 0 <= ra <= MASK:
        raise ValueError('register outside RV32')
    mem = dict(memory)
    regs = [0] * 32
    regs[10], regs[1] = a0, ra
    trace = []
    by_pc = {i[0]: i for i in code}
    pc = START
    while pc in by_pc:
        ins = by_pc[pc]; kind = ins[1]; args = ins[2:]
        nxt = pc + (2 if kind in ('srli', 'slli', 'or', 'andi', 'ret') else 4)
        if kind in ('lbu', 'lhu'):
            rd, base, imm = args; addr = (regs[base] + imm) & MASK
            n = 1 if kind == 'lbu' else 2
            value = sum(mem[(addr + i) & MASK] << (8 * i) for i in range(n))
            trace.append(('read', addr, n, value)); regs[rd] = value
        elif kind == 'sh':
            src, base, imm = args; addr = (regs[base] + imm) & MASK
            value = regs[src] & 0xffff
            trace.append(('write', addr, 2, value))
            for i in range(2): mem[(addr + i) & MASK] = value >> (8 * i) & 255
        elif kind == 'auipc': regs[args[0]] = (pc + args[1]) & MASK
        elif kind in ('srli', 'slli', 'andi', 'or'):
            rd, src, operand = args
            if kind == 'srli': value = regs[src] >> operand
            elif kind == 'slli': value = regs[src] << operand
            elif kind == 'andi': value = regs[src] & operand
            else: value = regs[src] | regs[operand]
            regs[rd] = value & MASK
        elif kind == 'beq':
            if regs[args[0]] == regs[args[1]]: nxt = args[2]
        elif kind == 'jal':
            if args[0]: regs[args[0]] = nxt
            nxt = args[1]
        elif kind == 'ret': nxt = regs[args[0]] & ~1
        else: raise ValueError('unknown operation')
        pc = nxt
        if kind in ('ret', 'jal'): break
    return {'memory': mem, 'trace': trace, 'pc': pc, 'ra': regs[1]}


def oracle(memory, a0, ra):
    """Independent formula and ordered abstract effects, not instruction execution."""
    if not 0 <= a0 <= MASK or not 0 <= ra <= MASK:
        raise ValueError('register outside RV32')
    mem = dict(memory); trace = []; values = []
    for offset in (6, 7, 8):
        addr = (a0 + offset) & MASK; v = mem[addr]
        trace.append(('read', addr, 1, v)); values.append(v)
    b6, b7, b8 = values
    value = (b6 >> 6) | (b7 << 2) | ((b8 & 1) << 10)
    old = mem[DEST] | mem[DEST + 1] << 8
    trace.append(('read', DEST, 2, old))
    if old == value: pc = ra & ~1
    else:
        trace.append(('write', DEST, 2, value))
        mem[DEST], mem[DEST + 1] = value & 255, value >> 8
        pc = 0x13c4e
    return {'memory': mem, 'trace': trace, 'pc': pc, 'ra': ra}


if __name__ == '__main__':
    for ins in inspect(BIN.read_bytes()): print(ins)
