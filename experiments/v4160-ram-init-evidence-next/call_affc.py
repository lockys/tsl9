"""Finite RV32/RVC slice from the equal branch to the call boundary."""
import hashlib
from pathlib import Path

BIN = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE, MASK = 0x8000, 0xffffffff


def sx(x, n):
    return x - (1 << n) if x & (1 << (n - 1)) else x


def decode(data):
    expected = [(0xaff6, 'lbu', 10, 8, 4), (0xaffa, 'andi', 10, 10, 31),
                (0xaffc, 'jal', 1, -1152)]
    out = []
    for want in expected:
        pc, kind = want[:2]; size = 2 if kind == 'andi' else 4; off = pc - BASE
        if off < 0 or off + size > len(data):
            raise ValueError('truncated instruction')
        w = int.from_bytes(data[off:off + size], 'little'); got = None
        if kind == 'lbu' and w & 127 == 3 and w >> 12 & 7 == 4:
            got = (pc, kind, w >> 7 & 31, w >> 15 & 31, sx(w >> 20, 12))
        elif kind == 'andi' and w & 0xec03 == 0x8801:
            reg = 8 + (w >> 7 & 7)
            got = (pc, kind, reg, reg, sx((w >> 12 & 1) << 5 | (w >> 2 & 31), 6))
        elif kind == 'jal' and w & 127 == 0x6f:
            imm = (w >> 31 << 20) | ((w >> 12 & 255) << 12) | ((w >> 20 & 1) << 11) | ((w >> 21 & 1023) << 1)
            got = (pc, kind, w >> 7 & 31, sx(imm, 21))
        if got != want:
            raise ValueError('unexpected instruction at %#x: %r' % (pc, got))
        out.append(got)
    return out


def inspect(data):
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('BIN identity mismatch')
    return decode(data)


def run(code, memory, registers, delta=0):
    if len(registers) != 32 or any(not isinstance(x, int) or not 0 <= x <= MASK for x in registers) or registers[0] != 0:
        raise ValueError('invalid RV32 registers')
    r = list(registers); mem = dict(memory); trace = []
    for pc, kind, *a in code:
        pc = (pc + delta) & MASK
        if kind == 'lbu':
            addr = (r[a[1]] + a[2]) & MASK; value = mem[addr]
            if not isinstance(value, int) or not 0 <= value <= 255:
                raise ValueError('memory value outside byte range')
            trace.append(('read', addr, 1, value)); r[a[0]] = value
        elif kind == 'andi': r[a[0]] = r[a[1]] & (a[2] & MASK)
        elif kind == 'jal':
            r[a[0]] = (pc + 4) & MASK
            return {'registers': r, 'memory': mem, 'trace': trace,
                    'pc': (pc + a[1]) & MASK, 'call_pc': pc}
        else: raise ValueError('unknown instruction')
    raise ValueError('missing call boundary')


def oracle(memory, registers, delta=0):
    mem = dict(memory); r = list(registers); addr = (r[8] + 4) & MASK
    value = mem[addr]
    if not isinstance(value, int) or not 0 <= value <= 255:
        raise ValueError('memory value outside byte range')
    r[10] = value & 31; r[1] = (0xb000 + delta) & MASK
    return {'registers': r, 'memory': mem, 'trace': [('read', addr, 1, value)],
            'pc': (0xab7c + delta) & MASK, 'call_pc': (0xaffc + delta) & MASK}
