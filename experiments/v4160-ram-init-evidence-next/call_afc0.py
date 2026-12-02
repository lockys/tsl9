"""Finite RV32 decoder for the 0xafa0..0xafc4 call preparation."""
import hashlib
from pathlib import Path

BIN = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, START, END, MASK = 0x8000, 0xafa0, 0xafc4, 0xffffffff


def sx(x, n):
    return x - (1 << n) if x & (1 << (n - 1)) else x


def decode(data):
    expected = [
        (0xafa0, 'auipc', 14, 0), (0xafa4, 'addi', 14, 14, -1198),
        (0xafa8, 'addi', 13, 0, 153), (0xafac, 'sltu', 12, 0, 12),
        (0xafb0, 'auipc', 11, 0x20001000), (0xafb4, 'addi', 11, 11, -205),
        (0xafb8, 'auipc', 10, 0x20001000), (0xafbc, 'addi', 10, 10, -212),
        (0xafc0, 'jal', 1, -1208)]
    out = []
    for want in expected:
        pc, kind = want[:2]; off = pc - BASE
        if off < 0 or off + 4 > len(data):
            raise ValueError('truncated instruction')
        w = int.from_bytes(data[off:off + 4], 'little')
        op, rd, f3, rs1, rs2 = w & 127, w >> 7 & 31, w >> 12 & 7, w >> 15 & 31, w >> 20 & 31
        got = None
        if kind == 'auipc' and op == 0x17:
            got = (pc, kind, rd, w & 0xfffff000)
        elif kind == 'addi' and op == 0x13 and f3 == 0:
            got = (pc, kind, rd, rs1, sx(w >> 20, 12))
        elif kind == 'sltu' and op == 0x33 and f3 == 3 and w >> 25 == 0:
            got = (pc, kind, rd, rs1, rs2)
        elif kind == 'jal' and op == 0x6f:
            imm = ((w >> 31) << 20) | ((w >> 12 & 255) << 12) | ((w >> 20 & 1) << 11) | ((w >> 21 & 1023) << 1)
            got = (pc, kind, rd, sx(imm, 21))
        if got != want:
            raise ValueError('unexpected instruction at %#x: %r' % (pc, got))
        out.append(got)
    return out


def inspect(data):
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('BIN identity mismatch')
    return decode(data)


def run(code, registers, delta=0):
    if len(registers) != 32 or any(not isinstance(x, int) or not 0 <= x <= MASK for x in registers) or registers[0] != 0:
        raise ValueError('invalid RV32 registers')
    r = list(registers)
    for ins in code:
        pc = (ins[0] + delta) & MASK; kind = ins[1]; a = ins[2:]
        if kind == 'auipc': r[a[0]] = (pc + a[1]) & MASK
        elif kind == 'addi': r[a[0]] = (r[a[1]] + a[2]) & MASK
        elif kind == 'sltu': r[a[0]] = int(r[a[1]] < r[a[2]])
        elif kind == 'jal':
            r[a[0]] = (pc + 4) & MASK
            return {'registers': r, 'pc': (pc + a[1]) & MASK, 'call_pc': pc}
        else: raise ValueError('unknown instruction')
    raise ValueError('missing call boundary')


def oracle(registers, delta=0):
    """Handwritten arithmetic oracle, not an invocation of the existing C."""
    r = list(registers)
    r[14] = (0xaaf2 + delta) & MASK
    r[13] = 0x99
    r[12] = int(r[12] != 0)
    r[11] = (0x2000bee3 + delta) & MASK
    r[10] = (0x2000bee4 + delta) & MASK
    r[1] = (0xafc4 + delta) & MASK
    return {'registers': r, 'pc': (0xab08 + delta) & MASK, 'call_pc': (0xafc0 + delta) & MASK}
