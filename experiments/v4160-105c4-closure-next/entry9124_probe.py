"""Offline RV32IC entry and first table scan; no provider is executed."""
import hashlib
from pathlib import Path

BIN = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
MASK = 0xffffffff
SIZES = {0x9124: 2, 0x9126: 2, 0x9128: 2, 0x912a: 2, 0x912c: 2,
         0x912e: 2, 0x9130: 2, 0x9132: 4, 0x9136: 4, 0x913a: 2,
         0x9188: 4, 0x918c: 4, 0x9190: 2, 0x9192: 2, 0x9194: 2,
         0x9196: 2, 0x9198: 2, 0x919a: 2, 0x919c: 2, 0x919e: 4,
         0x91fe: 2, 0x9200: 2, 0x9202: 4,
         0x91a2: 2, 0x91a4: 4, 0x91a8: 2, 0x91aa: 2, 0x91ac: 2,
         0x91ae: 4, 0x91b2: 2, 0x91b4: 2,
         0x91b6: 2, 0x91b8: 4, 0x91bc: 2, 0x91be: 4,
         0x91c2: 4, 0x91c6: 2, 0x91c8: 4, 0x91cc: 4,
         0x9206: 2, 0x9208: 2, 0x920a: 2, 0x920c: 2, 0x920e: 2,
         0x9210: 4, 0x9214: 2, 0x9216: 4, 0x921a: 2, 0x921c: 2,
         0x921e: 4, 0x9222: 4, 0x9226: 4, 0x922a: 2, 0x922c: 2,
         0x922e: 2, 0x91d0: 4, 0x91d4: 4, 0x91d8: 2, 0x91da: 4,
         0x91de: 2, 0x91e0: 4, 0x91e4: 4, 0x91e8: 2,
         0x9234: 2, 0x9236: 2, 0x9238: 2, 0x923a: 2, 0x923c: 2,
         0x923e: 2, 0x9240: 2, 0x9242: 2, 0x9244: 2, 0x9246: 2,
         0x9248: 4, 0x924c: 2, 0x924e: 2}


def check(ok, why):
    if not ok:
        raise ValueError(why)


def image():
    raw = BIN.read_bytes()
    check(len(raw) == 76800 and hashlib.sha256(raw).hexdigest() == SHA256, 'image identity')
    return raw


def sx(v, n):
    return v - (1 << n) if v & (1 << (n - 1)) else v


def decode(raw, pc):
    check(pc in SIZES, 'unknown instruction')
    size = SIZES[pc]
    off = pc - 0x8000
    check(off >= 0 and off + size <= len(raw), 'truncated')
    h = int.from_bytes(raw[off:off + 2], 'little')
    check((2 if h & 3 != 3 else 4) == size, 'length')
    if size == 4:
        w = int.from_bytes(raw[off:off + 4], 'little')
        op, rd, f, rs = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31
        b, top = (w >> 20) & 31, w >> 25
        if op == 0x17:
            return ('auipc', rd, w & 0xfffff000, 4)
        if op == 0x37:
            return ('lui', rd, w & 0xfffff000, 4)
        if op == 3 and f in (2, 4):
            return ('lw' if f == 2 else 'lbu', rd, rs, sx(w >> 20, 12), 4)
        if op == 0x23 and f in (0, 2):
            imm = sx(((w >> 25) << 5) | ((w >> 7) & 31), 12)
            return ('sb' if f == 0 else 'sw', rs, b, imm, 4)
        if op == 0x33 and top == 1 and f in (0, 5):
            return ('mul' if f == 0 else 'divu', rd, rs, b, 4)
        if op == 0x33 and top == 0 and f == 1:
            return ('sll', rd, rs, b, 4)
        if op == 0x13 and f == 0:
            return ('addi', rd, rs, sx(w >> 20, 12), 4)
        if op == 0x63 and f == 1:
            imm = ((w >> 31) & 1) << 12 | ((w >> 7) & 1) << 11 | ((w >> 25) & 63) << 5 | ((w >> 8) & 15) << 1
            return ('bne', rs, (w >> 20) & 31, (pc + sx(imm, 13)) & MASK, 4)
    else:
        q, f, rd, rs = h & 3, h >> 13, (h >> 7) & 31, (h >> 2) & 31
        imm = sx(((h >> 2) & 31) | ((h >> 7) & 32), 6)
        if q == 1 and f == 0 and rd:
            return ('addi', rd, rd, imm, 2)
        if q == 1 and f == 2 and rd:
            return ('addi', rd, 0, imm, 2)
        if q == 1 and f == 3 and rd == 2:
            v = ((h >> 12) & 1) << 9 | ((h >> 6) & 1) << 4 | ((h >> 5) & 1) << 6 | ((h >> 3) & 3) << 7 | ((h >> 2) & 1) << 5
            check(v != 0, 'reserved addi16sp')
            return ('addi', 2, 2, sx(v, 10), 2)
        if q == 2 and f == 6:
            return ('sw', 2, rs, ((h >> 9) & 15) * 4 + ((h >> 7) & 3) * 64, 2)
        if q == 0 and f in (2, 6):
            offset = ((h >> 10) & 7) * 8 + ((h >> 6) & 1) * 4 + ((h >> 5) & 1) * 64
            base, reg = 8 + ((h >> 7) & 7), 8 + ((h >> 2) & 7)
            return ('lw', reg, base, offset, 2) if f == 2 else ('sw', base, reg, offset, 2)
        if q == 2 and f == 2 and rd:
            offset = ((h >> 12) & 1) * 32 + ((h >> 4) & 7) * 4 + ((h >> 2) & 3) * 64
            return ('lw', rd, 2, offset, 2)
        if q == 2 and f == 0 and rd and not (h & 0x1000):
            return ('slli', rd, rd, (h >> 2) & 31, 2)
        if q == 1 and h & 0xec03 == 0x8001 and not (h & 0x1000):
            rd2 = 8 + ((h >> 7) & 7)
            return ('srli', rd2, rd2, (h >> 2) & 31, 2)
        if q == 2 and h & 0xf003 == 0x9002 and rd and rs:
            return ('add', rd, rd, rs, 2)
        if q == 2 and h & 0xf07f in (0x8002, 0x9002) and rd:
            return ('jalr', 1 if h & 0x1000 else 0, rd, 0, 2)
        if q == 1 and f == 5:
            off = ((h >> 12) & 1) << 11 | ((h >> 11) & 1) << 4 | ((h >> 9) & 3) << 8 | ((h >> 8) & 1) << 10 | ((h >> 7) & 1) << 6 | ((h >> 6) & 1) << 7 | ((h >> 3) & 7) << 1 | ((h >> 2) & 1) << 5
            return ('jump', (pc + sx(off, 12)) & MASK, 2)
        if q == 2 and h & 0xf003 == 0x8002 and rd and rs:
            return ('addi', rd, rs, 0, 2)
        if q == 1 and f in (6, 7):
            offset = ((h >> 12) & 1) << 8 | ((h >> 10) & 3) << 3 | ((h >> 5) & 3) << 6 | ((h >> 3) & 3) << 1 | ((h >> 2) & 1) << 5
            return ('beq' if f == 6 else 'bne', 8 + ((h >> 7) & 7), 0, (pc + sx(offset, 9)) & MASK, 2)
    raise ValueError('unsupported encoding')


def run(raw, registers, memory, follow=False):
    return _execute(raw, registers, memory, SHA256, follow)


def _execute(raw, registers, memory, expected_hash, follow=False):
    # Mutation experiments must explicitly supply their own digest; run() never does.
    check(len(raw) == 76800 and hashlib.sha256(raw).hexdigest() == expected_hash, 'image identity')
    check(len(registers) == 32 and all(isinstance(v, int) and 0 <= v <= MASK for v in registers), 'registers')
    r = list(registers)
    check(r[0] == 0 and r[1] == 0x10866 and r[10:14] == [0x107c0, 0, 2000, 0], 'entry')
    check(all(isinstance(a, int) and 0 <= a <= MASK and isinstance(v, int) and 0 <= v <= 255 and not 0x8000 <= a < 0x8000 + len(raw) for a, v in memory.items()), 'memory')
    m = dict(memory)
    pc, events, trace = 0x9124, [], []
    for _ in range(512):
        if not follow and pc in (0x91a2, 0x9206):
            return {'pc': pc, 'boundary': 'match' if pc == 0x91a2 else 'not-found',
                    'registers': r, 'memory': m, 'events': events, 'trace': trace}
        ins = decode(raw, pc)
        if ins[0] == 'jalr':
            target = (r[ins[2]] + ins[3]) & MASK & ~1
            return {'pc': pc, 'boundary': 'return' if ins[1] == 0 else 'provider',
                    'target': target, 'registers': r, 'memory': m, 'events': events, 'trace': trace,
                    'instruction': ins}
        trace.append((pc, ins))
        op = ins[0]
        nxt = (pc + ins[-1]) & MASK
        if op == 'addi': r[ins[1]] = (r[ins[2]] + ins[3]) & MASK
        elif op == 'auipc': r[ins[1]] = (pc + ins[2]) & MASK
        elif op == 'lui': r[ins[1]] = ins[2]
        elif op in ('add', 'mul', 'divu', 'sll'):
            a, b = r[ins[2]], r[ins[3]]
            r[ins[1]] = ((a + b if op == 'add' else a * b if op == 'mul' else
                          (a // b if b else MASK) if op == 'divu' else a << (b & 31)) & MASK)
        elif op in ('slli', 'srli'):
            r[ins[1]] = ((r[ins[2]] << ins[3]) & MASK if op == 'slli' else r[ins[2]] >> ins[3])
        elif op in ('lw', 'lbu'):
            addr = (r[ins[2]] + ins[3]) & MASK
            width = 4 if op == 'lw' else 1
            check(addr % width == 0, 'unaligned load')
            addresses = [(addr + i) & MASK for i in range(width)]
            check(all(a in m or 0x8000 <= a < 0x8000 + len(raw) for a in addresses), 'unmapped load')
            v = sum((raw[a - 0x8000] if 0x8000 <= a < 0x8000 + len(raw) else m[a]) << (8 * i) for i, a in enumerate(addresses))
            events.append((pc, 'read', addr, width, v))
            r[ins[1]] = v
        elif op in ('sw', 'sb'):
            addr = (r[ins[1]] + ins[3]) & MASK
            width = 4 if op == 'sw' else 1
            check(addr % width == 0, 'unaligned store')
            addresses = [(addr + i) & MASK for i in range(width)]
            check(all(not 0x8000 <= a < 0x8000 + len(raw) for a in addresses), 'ROM write')
            check(all(a in m for a in addresses), 'unmapped store')
            v = r[ins[2]] & (MASK if width == 4 else 255)
            for i, a in enumerate(addresses): m[a] = (v >> (8 * i)) & 255
            events.append((pc, 'write', addr, width, v))
        elif op in ('beq', 'bne'):
            if (r[ins[1]] == r[ins[2]]) == (op == 'beq'): nxt = ins[3]
        elif op == 'jump': nxt = ins[1]
        else: raise ValueError('operation')
        r[0] = 0
        pc = nxt
    raise ValueError('step limit')
