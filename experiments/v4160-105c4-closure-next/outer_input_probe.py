#!/usr/bin/env python3
"""Offline bounded RV32IC path model. No target code is executed."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
MASK = 0xffffffff
# Exact instruction encodings are an independent semantic guard, also exercised
# for in-memory mutation tests. All fetches go through the same guard.
WINDOWS = {
 0x14d2e: '411122c406c62a84ef308fd6994763efa77417670000130787970a053a951c41ba978287',
 0x829e: '17450020034575d18280',
 0x153da: '835704001307900a638ae7021307c021e39ce79a22852244b24041016fb0efd4',
}
TABLE = 0x1a6b8

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def image():
    raw = BIN.read_bytes()
    require(len(raw) == 76800 and hashlib.sha256(raw).hexdigest() == SHA, 'image identity')
    return raw

def sx(x, n):
    return x - (1 << n) if x & (1 << (n-1)) else x

def read_rom(raw, addr, n):
    off = addr - 0x8000
    require(0 <= off and off+n <= len(raw), 'ROM bounds')
    return int.from_bytes(raw[off:off+n], 'little')

def decode(raw, pc):
    expected = None
    for start, text in WINDOWS.items():
        blob = bytes.fromhex(text)
        if start <= pc < start + len(blob):
            off = pc - start
            h = read_rom(raw, pc, 2)
            size = 4 if h & 3 == 3 else 2
            require(off + size <= len(blob) and raw[pc-0x8000:pc-0x8000+size] == blob[off:off+size], 'instruction identity')
            expected = (h, size)
            break
    require(expected is not None, 'unknown PC')
    h, size = expected
    if size == 2:
        rd, rs = (h >> 7) & 31, (h >> 2) & 31
        if h & 0xe003 == 0x0001 and rd:
            return ('addi', rd, rd, sx(((h >> 2) & 31) | ((h >> 7) & 32), 6), size)
        if h & 0xe003 == 0x4001 and rd:
            return ('addi', rd, 0, sx(((h >> 2) & 31) | ((h >> 7) & 32), 6), size)
        if h & 0xe003 == 0xc002:
            return ('store', 2, rs, ((h >> 9) & 15) * 4 | ((h >> 7) & 3) * 64, 4, size)
        if h & 0xe003 == 0x4002 and rd:
            return ('load', rd, 2, ((h >> 12) & 1) * 32 | ((h >> 4) & 7) * 4 | ((h >> 2) & 3) * 64, 4, size)
        if h & 0xf003 == 0x8002 and rd and rs:
            return ('addi', rd, rs, 0, size)
        if h & 0xf003 == 0x9002 and rd and rs:
            return ('add', rd, rd, rs, size)
        if h & 0xf07f == 0x8002 and rd:
            return ('jalr', 0, rd, 0, size)
        if h & 0xe003 == 0x4000:
            return ('load', 8+((h>>2)&7), 8+((h>>7)&7), ((h>>10)&7)*8 | ((h>>6)&1)*4 | ((h>>5)&1)*64, 4, size)
        if h & 0xe003 == 0x0002 and rd:
            return ('slli', rd, rd, ((h>>2)&31) | ((h>>7)&32), size)
        raise ValueError('unsupported compressed instruction')
    w = read_rom(raw, pc, 4)
    op, rd, f, a, b = w & 127, (w>>7)&31, (w>>12)&7, (w>>15)&31, (w>>20)&31
    if op == 0x17:
        return ('auipc', rd, w & 0xfffff000, size)
    if op == 0x13 and f == 0:
        return ('addi', rd, a, sx(w>>20, 12), size)
    if op == 3 and f in (2,4,5):
        return ('load', rd, a, sx(w>>20,12), {2:4,4:1,5:2}[f], size)
    if op == 0x63 and f in (0,1,6):
        imm = ((w>>31)&1)<<12 | ((w>>7)&1)<<11 | ((w>>25)&63)<<5 | ((w>>8)&15)<<1
        return ('branch', f, a, b, (pc+sx(imm,13)) & MASK, size)
    if op == 0x6f:
        imm = ((w>>31)&1)<<20 | ((w>>12)&255)<<12 | ((w>>20)&1)<<11 | ((w>>21)&1023)<<1
        return ('jal', rd, (pc+sx(imm,21)) & MASK, size)
    raise ValueError('unsupported instruction')

def run(raw, regs, memory, start=0x14d2e, stop=0x10944):
    """Execute only selected PCs. memory is a shared byte-addressed RAM map."""
    require(all(isinstance(addr, int) and 0 <= addr <= MASK and
                not 0x8000 <= addr < 0x8000 + len(raw) for addr in memory),
            'RAM overlaps ROM or invalid address')
    r = list(regs)
    require(len(r) == 32 and all(isinstance(v, int) and 0 <= v <= MASK for v in r), 'registers')
    r[0] = 0
    pc, trace = start, []
    for _ in range(64):
        if pc == stop:
            return r, memory, trace
        ins = decode(raw, pc); trace.append((pc, ins)); op = ins[0]; nxt = (pc+ins[-1]) & MASK
        if op == 'addi': r[ins[1]] = (r[ins[2]]+ins[3]) & MASK
        elif op == 'add': r[ins[1]] = (r[ins[2]]+r[ins[3]]) & MASK
        elif op == 'slli':
            require(ins[3] < 32, 'invalid RV32 shift'); r[ins[1]] = (r[ins[2]] << ins[3]) & MASK
        elif op == 'auipc': r[ins[1]] = (pc+ins[2]) & MASK
        elif op in ('load','store'):
            base, delta, n = (ins[2],ins[3],ins[4]) if op == 'load' else (ins[1],ins[3],ins[4])
            addr = (r[base]+delta) & MASK
            require(addr % n == 0 and addr+n <= 1 << 32, 'alignment/wrap')
            if op == 'load' and TABLE <= addr and addr+n <= TABLE+28:
                require(addr == TABLE + 12 and n == 4, 'unsupported table edge')
                value = read_rom(raw, addr, n)
                require((TABLE + value) & MASK == 0x153da, 'table edge identity')
            else:
                require(addr+n <= 0x8000 or addr >= 0x8000 + len(raw), 'RAM access overlaps ROM')
                require(all(addr+i in memory for i in range(n)), 'unmapped RAM')
                if op == 'load': value = sum(memory[addr+i] << (8*i) for i in range(n))
                else:
                    for i in range(n): memory[addr+i] = (r[ins[2]] >> (8*i)) & 255
            if op == 'load': r[ins[1]] = value
        elif op == 'branch':
            f,a,b,target = ins[1:5]
            if {0:r[a] == r[b],1:r[a] != r[b],6:r[a] < r[b]}[f]: nxt = target
        elif op == 'jal': r[ins[1]], nxt = nxt, ins[2]
        elif op == 'jalr':
            target = (r[ins[2]]+ins[3]) & MASK & ~1
            r[ins[1]], nxt = nxt, target
        else: raise ValueError('unknown operation')
        r[0] = 0
        pc = nxt
    raise ValueError('step limit')
