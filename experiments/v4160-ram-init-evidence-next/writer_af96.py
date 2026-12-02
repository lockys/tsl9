"""Pinned RV32 slice, with successful byte accesses only; not a general emulator."""
import hashlib
from pathlib import Path

BIN = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, START, END, DEST, MASK = 0x8000, 0xaf84, 0xafa0, 0x2000bee7, 0xffffffff


def sx(x, bits):
    return x - (1 << bits) if x & (1 << (bits - 1)) else x


def decode(data):
    """Decode and strictly validate all fields, including compressed encodings."""
    expected = [
        (0xaf84, 'lbu', 12, 8, 3), (0xaf88, 'auipc', 15, 0x20001000),
        (0xaf8c, 'lbu', 15, 15, -161), (0xaf90, 'srli', 12, 12, 4),
        (0xaf92, 'beq', 15, 12, 0xaff6), (0xaf96, 'auipc', 15, 0x20001000),
        (0xaf9a, 'sb', 12, 15, -175), (0xaf9e, 'andi', 12, 12, 3)]
    result = []
    for want in expected:
        pc, kind = want[:2]
        size = 2 if kind in ('srli', 'andi') else 4
        off = pc - BASE
        if off < 0 or off + size > len(data):
            raise ValueError('truncated instruction')
        w = int.from_bytes(data[off:off + size], 'little')
        op, rd, f3, rs1, rs2 = w & 127, w >> 7 & 31, w >> 12 & 7, w >> 15 & 31, w >> 20 & 31
        got = None
        if kind == 'lbu' and op == 3 and f3 == 4:
            got = (pc, kind, rd, rs1, sx(w >> 20, 12))
        elif kind == 'auipc' and op == 0x17:
            got = (pc, kind, rd, w & 0xfffff000)
        elif kind == 'sb' and op == 0x23 and f3 == 0:
            got = (pc, kind, rs2, rs1, sx((w >> 25 << 5) | (w >> 7 & 31), 12))
        elif kind == 'beq' and op == 0x63 and f3 == 0:
            imm = (w >> 31 << 12) | ((w >> 7 & 1) << 11) | ((w >> 25 & 63) << 5) | ((w >> 8 & 15) << 1)
            got = (pc, kind, rs1, rs2, (pc + sx(imm, 13)) & MASK)
        elif kind in ('srli', 'andi') and w & 0xec03 == {'srli': 0x8001, 'andi': 0x8801}[kind]:
            r = 8 + (w >> 7 & 7)
            imm = ((w >> 12 & 1) << 5) | (w >> 2 & 31)
            got = (pc, kind, r, r, sx(imm, 6) if kind == 'andi' else imm)
        if got != want:
            raise ValueError('unexpected instruction at %#x: %r' % (pc, got))
        result.append(got)
    return result


def inspect(data):
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('BIN identity mismatch')
    return decode(data)


def read_byte(memory, address):
    value = memory[address]
    if not isinstance(value, int) or not 0 <= value <= 255:
        raise ValueError('memory value outside byte range')
    return value


def run(code, memory, s0):
    if not 0 <= s0 <= MASK:
        raise ValueError('register outside RV32')
    mem = dict(memory); regs = [0] * 32; regs[8] = s0; trace = []
    by_pc = {ins[0]: ins for ins in code}; pc = START
    while pc in by_pc:
        ins = by_pc[pc]; kind = ins[1]; args = ins[2:]
        nxt = pc + (2 if kind in ('srli', 'andi') else 4)
        if kind == 'lbu':
            rd, base, imm = args; addr = (regs[base] + imm) & MASK
            value = read_byte(mem, addr); trace.append(('read', addr, 1, value)); regs[rd] = value
        elif kind == 'sb':
            src, base, imm = args; addr = (regs[base] + imm) & MASK
            value = regs[src] & 255; trace.append(('write', addr, 1, value)); mem[addr] = value
        elif kind == 'auipc': regs[args[0]] = (pc + args[1]) & MASK
        elif kind == 'srli': regs[args[0]] = regs[args[1]] >> args[2]
        elif kind == 'andi': regs[args[0]] = regs[args[1]] & args[2]
        elif kind == 'beq':
            if regs[args[0]] == regs[args[1]]: nxt = args[2]
        else: raise ValueError('unknown instruction')
        pc = nxt
    return {'memory': mem, 'trace': trace, 'pc': pc, 'a2': regs[12], 'a5': regs[15]}


def oracle(memory, s0):
    """Independent direct formula for ordered accesses and final registers."""
    if not 0 <= s0 <= MASK:
        raise ValueError('register outside RV32')
    mem = dict(memory); src = (s0 + 3) & MASK
    byte = read_byte(mem, src); old = read_byte(mem, DEST); value = byte >> 4
    trace = [('read', src, 1, byte), ('read', DEST, 1, old)]
    if value == old:
        return {'memory': mem, 'trace': trace, 'pc': 0xaff6, 'a2': value, 'a5': old}
    trace.append(('write', DEST, 1, value)); mem[DEST] = value
    return {'memory': mem, 'trace': trace, 'pc': END, 'a2': value & 3, 'a5': (0xaf96 + 0x20001000) & MASK}


if __name__ == '__main__':
    for ins in inspect(BIN.read_bytes()): print(ins)
