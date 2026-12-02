"""Bounded RV32/RVC decode and execution of the b2fe predecessor gate."""
import hashlib
from pathlib import Path

BIN = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
MASK = 0xffffffff
# PC, operation, operands. Branch destinations include the out-of-slice ret.
EXPECTED = (
 (0xb2fe,'lbu',14,10,3), (0xb302,'lbu',15,3,199),
 (0xb306,'addi',13,15,-4), (0xb30a,'sltiu',13,13,1),
 (0xb30e,'andi',14,14,7), (0xb310,'sb',13,3,352),
 (0xb314,'bne',14,0,0xb322), (0xb316,'li',14,4),
 (0xb318,'bne',15,14,0xb340), (0xb31c,'sb',0,3,199),
 (0xb320,'ret',1), (0xb322,'li',13,5),
 (0xb324,'bne',14,13,0xb336), (0xb328,'li',14,4),
 (0xb32a,'beq',15,14,0xb370), (0xb32e,'addi',15,15,1),
 (0xb330,'sb',15,3,199), (0xb334,'ret',1),
 (0xb336,'li',13,4), (0xb338,'bne',14,13,0xb370),
 (0xb33c,'bne',15,14,0xb370), (0xb370,'ret',1))


def sx(v, n):
    return v - (1 << n) if v & (1 << (n-1)) else v


def decode(data):
    result = []
    for expected in EXPECTED:
        pc = expected[0]; off = pc - 0x8000
        if off < 0 or off + 2 > len(data):
            raise ValueError('truncated instruction')
        h = int.from_bytes(data[off:off+2], 'little')
        size = 4 if h & 3 == 3 else 2
        if off + size > len(data):
            raise ValueError('truncated instruction')
        w = int.from_bytes(data[off:off+size], 'little')
        op, rd, f, rs1, rs2 = w & 127, w >> 7 & 31, w >> 12 & 7, w >> 15 & 31, w >> 20 & 31
        got = None
        if size == 4 and op == 3 and f == 4:
            got = (pc,'lbu',rd,rs1,sx(w >> 20,12))
        elif size == 4 and op == 0x13 and f in (0,3):
            got = (pc, 'addi' if f == 0 else 'sltiu', rd,rs1,sx(w >> 20,12))
        elif size == 4 and op == 0x23 and f == 0:
            got = (pc,'sb',rs2,rs1,sx((w >> 25 << 5) | (w >> 7 & 31),12))
        elif size == 4 and op == 0x63 and f in (0,1):
            imm = (w >> 31 << 12) | ((w >> 7 & 1) << 11) | ((w >> 25 & 63) << 5) | ((w >> 8 & 15) << 1)
            got = (pc, 'beq' if f == 0 else 'bne',rs1,rs2,(pc + sx(imm,13)) & MASK)
        elif size == 2 and h & 0xec03 == 0x8801:
            r = 8 + (h >> 7 & 7); imm = (h >> 2 & 31) | ((h >> 12 & 1) << 5)
            got = (pc,'andi',r,r,sx(imm,6))
        elif size == 2 and h & 0xe003 == 0xe001:
            imm = ((h >> 12 & 1) << 8) | ((h >> 10 & 3) << 3) | ((h >> 5 & 3) << 6) | ((h >> 3 & 3) << 1) | ((h >> 2 & 1) << 5)
            got = (pc,'bne',8+(h >> 7 & 7),0,(pc + sx(imm,9)) & MASK)
        elif size == 2 and h & 0xe003 == 0x4001:
            got = (pc,'li',h >> 7 & 31,sx((h >> 2 & 31) | ((h >> 12 & 1) << 5),6))
        elif size == 2 and h & 0xe003 == 1:
            r = h >> 7 & 31
            got = (pc,'addi',r,r,sx((h >> 2 & 31) | ((h >> 12 & 1) << 5),6))
        elif size == 2 and h & 0xf07f == 0x8002:
            got = (pc,'ret',h >> 7 & 31)
        if got != expected:
            raise ValueError('unexpected instruction at %#x: %r' % (pc, got))
        result.append(got)
    return result


def inspect(data):
    if len(data) != 76800 or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('BIN identity mismatch')
    return decode(data)


def run(code, memory, gp, a0, ra):
    if any(not 0 <= x <= MASK for x in (gp,a0,ra)):
        raise ValueError('register outside RV32')
    mem = dict(memory); events = []; regs = [0]*32
    regs[3], regs[10], regs[1] = gp,a0,ra
    instructions = {i[0]: i for i in code}; pc = 0xb2fe
    while True:
        if pc == 0xb340:
            return mem,events,pc,None,regs[1]
        ins = instructions[pc]; op = ins[1]; args = ins[2:]
        size = 2 if pc in (0xb30e,0xb314,0xb316,0xb320,0xb322,0xb328,0xb32e,0xb334,0xb336,0xb370) else 4
        nxt = pc + size
        if op == 'lbu':
            d,b,i = args; addr = (regs[b]+i)&MASK; value = mem[addr]
            events.append(('read',addr,value)); regs[d] = value
        elif op == 'sb':
            s,b,i = args; addr = (regs[b]+i)&MASK; value = regs[s]&255
            events.append(('write',addr,value)); mem[addr] = value
        elif op in ('addi','sltiu','andi'):
            d,s,i = args
            v = ((regs[s]+i)&MASK if op == 'addi' else int(regs[s] < (i&MASK)) if op == 'sltiu' else regs[s]&i)
            regs[d] = v & MASK
        elif op == 'li': regs[args[0]] = args[1]&MASK
        elif op in ('beq','bne'):
            a,b,target = args
            if (regs[a] == regs[b]) == (op == 'beq'): nxt = target
        elif op == 'ret':
            return mem,events,regs[args[0]] & ~1,pc,regs[1]
        else: raise ValueError('unknown instruction')
        pc = nxt


def oracle(memory, gp, a0, ra):
    mem = dict(memory); events = []
    ka = (a0+3) % 0x100000000; sa = (gp+199) % 0x100000000
    flag = (gp+352) % 0x100000000
    raw = mem[ka]; events.append(('read',ka,raw))
    state = mem[sa]; events.append(('read',sa,state))
    k = raw % 8
    v = int(state == 4); mem[flag] = v; events.append(('write',flag,v))
    ret = None
    if k == 0:
        if state == 4:
            mem[sa] = 0; events.append(('write',sa,0)); ret = 0xb320
    elif k == 5:
        if state != 4:
            v = (state+1) % 256; mem[sa] = v; events.append(('write',sa,v)); ret = 0xb334
        else: ret = 0xb370
    elif k != 4 or state != 4: ret = 0xb370
    return mem,events,(0xb340 if ret is None else ra & ~1),ret,ra


if __name__ == '__main__':
    for instruction in inspect(BIN.read_bytes()): print(instruction)
