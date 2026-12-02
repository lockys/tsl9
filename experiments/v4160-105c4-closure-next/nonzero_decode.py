#!/usr/bin/env python3
"""Finite RV32IC decoder and interpreter for the byte-4 continuation."""
import hashlib
from pathlib import Path

BIN = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
MASK = 0xffffffff
WINDOWS = {0x1084c: '0145ef70ff9b81461306007d814517050000130565f6ef803f8c',
           0x820c: '894763e7a7009387010caa97a38007008280'}

# Independently established instruction starts and encoded lengths, not inferred
# from potentially mutated bytes (which could otherwise redefine boundaries).
INSTRUCTIONS = {0x1084c: 2, 0x1084e: 4, 0x10852: 2, 0x10854: 4,
                0x10858: 2, 0x1085a: 4, 0x1085e: 4, 0x10862: 4,
                0x820c: 2, 0x820e: 4, 0x8212: 4, 0x8216: 2,
                0x8218: 4, 0x821c: 2}

def require(ok, message):
    if not ok: raise ValueError(message)

def signed(x, bits):
    return x - (1 << bits) if x & (1 << (bits-1)) else x

def verify(raw):
    require(len(raw) == 76800 and hashlib.sha256(raw).hexdigest() == SHA, 'image identity')
    for pc, data in WINDOWS.items():
        blob = bytes.fromhex(data)
        require(raw[pc-0x8000:pc-0x8000+len(blob)] == blob, 'window identity')

def decode(raw, pc):
    require(pc in INSTRUCTIONS, 'unknown PC')
    size = INSTRUCTIONS[pc]
    require(any(start <= pc and pc + size <= start + len(bytes.fromhex(data))
                for start, data in WINDOWS.items()), 'instruction outside window')
    off = pc - 0x8000
    require(off >= 0 and off + size <= len(raw), 'truncated instruction')
    h = int.from_bytes(raw[off:off+2], 'little')
    require((2 if h & 3 != 3 else 4) == size, 'instruction length')
    if h & 3 != 3:
        rd, rs = (h >> 7) & 31, (h >> 2) & 31
        if h & 0xe003 == 0x4001 and rd:
            return ('addi', rd, 0, signed(((h >> 2) & 31) | ((h >> 7) & 32), 6), 2)
        if h & 0xf003 == 0x9002 and rd and rs:
            return ('add', rd, rd, rs, 2)
        if h & 0xf07f == 0x8002 and rd:
            return ('jalr', 0, rd, 0, 2)
        raise ValueError('unsupported compressed instruction')
    w = int.from_bytes(raw[off:off+4], 'little')
    op, rd, f, a, b = w & 127, (w>>7)&31, (w>>12)&7, (w>>15)&31, (w>>20)&31
    if op == 0x13 and f == 0: return ('addi', rd, a, signed(w>>20, 12), 4)
    if op == 0x17: return ('auipc', rd, w & 0xfffff000, 4)
    if op == 0x23 and f == 0: return ('sb', a, b, signed(((w>>25)<<5)|((w>>7)&31),12), 4)
    if op == 0x63 and f == 6:
        imm = ((w>>31)&1)<<12 | ((w>>7)&1)<<11 | ((w>>25)&63)<<5 | ((w>>8)&15)<<1
        return ('bltu', a, b, (pc+signed(imm,13)) & MASK, 4)
    if op == 0x6f:
        imm = ((w>>31)&1)<<20 | ((w>>12)&255)<<12 | ((w>>20)&1)<<11 | ((w>>21)&1023)<<1
        return ('jal', rd, (pc+signed(imm,21)) & MASK, 4)
    raise ValueError('unsupported instruction')

def run(raw, registers, memory):
    verify(raw)
    require(len(registers) == 32 and all(isinstance(x,int) and 0 <= x <= MASK for x in registers), 'registers')
    require(all(isinstance(a,int) and 0 <= a <= MASK and isinstance(v,int) and 0 <= v <= 255 and not 0x8000 <= a < 0x8000+len(raw) for a,v in memory.items()), 'RAM')
    r = list(registers)
    require(r[0] == 0 and r[8] == 1 and r[10] == 1 and r[1] == 0x10848, 'nonzero entry')
    pc, steps, events = 0x1084c, [], []
    for _ in range(32):
        if pc == 0x9124: return {'pc': pc, 'registers': r, 'memory': memory, 'steps': steps, 'events': events}
        ins = decode(raw, pc); steps.append((pc, ins)); op = ins[0]; nxt = (pc+ins[-1]) & MASK
        if op == 'addi': r[ins[1]] = (r[ins[2]]+ins[3]) & MASK
        elif op == 'add': r[ins[1]] = (r[ins[2]]+r[ins[3]]) & MASK
        elif op == 'auipc': r[ins[1]] = (pc+ins[2]) & MASK
        elif op == 'sb':
            addr = (r[ins[1]]+ins[3]) & MASK
            require(addr in memory, 'unmapped RAM write')
            memory[addr] = r[ins[2]] & 255
            events.append((pc, 'write', addr, 1, memory[addr]))
        elif op == 'bltu':
            if r[ins[1]] < r[ins[2]]: nxt = ins[3]
        elif op == 'jal': r[ins[1]], nxt = nxt, ins[2]
        elif op == 'jalr':
            target = (r[ins[2]] + ins[3]) & MASK & ~1
            r[ins[1]], nxt = nxt, target
        else: raise ValueError('operation')
        r[0] = 0; pc = nxt
    raise ValueError('step limit')
