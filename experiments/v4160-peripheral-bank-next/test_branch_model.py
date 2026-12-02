#!/usr/bin/env python3
"""Offline, bounded RV32 instruction-field interpreter; no device access."""
import ctypes
import hashlib
import itertools
import random
import subprocess
from pathlib import Path
from test_next_fragment import Memory, READ, MASK, BIN, PIN, VCVARS, check, signed

HERE = Path(__file__).resolve().parent
# Tuples: width, opcode, operands; branch/jump targets are absolute PCs.
EXPECTED = {
 0x18cde:(2,'bnez',12,0x18d66),
 0x18ce0:(2,'lw',14,11,0), 0x18ce2:(4,'lw',12,15,384),
 0x18ce6:(2,'slli',14,21), 0x18ce8:(2,'or',14,10),
 0x18cea:(2,'or',14,12),
 0x18d66:(2,'lw',14,11,4), 0x18d68:(4,'lw',16,15,384),
 0x18d6c:(2,'slli',14,3), 0x18d6e:(2,'or',14,10),
 0x18d70:(2,'or',14,12), 0x18d72:(4,'or3',14,14,16),
 0x18d76:(2,'j',0x18cec),
}

def decode(pc, data):
    check(len(data) >= 2, 'truncated')
    h = int.from_bytes(data[:2], 'little')
    if h & 3 != 3:
        if h & 0xe003 == 0xe001: # C.BNEZ
            imm = ((h>>12 & 1)<<8 | (h>>10 & 3)<<3 | (h>>5 & 3)<<6 | (h>>3 & 3)<<1 | (h>>2 & 1)<<5)
            return (2,'bnez',8+(h>>7 & 7),pc+signed(imm,9))
        if h & 0xe003 == 0xa001: # C.J
            imm = ((h>>12 & 1)<<11 | (h>>11 & 1)<<4 | (h>>9 & 3)<<8 | (h>>8 & 1)<<10 | (h>>7 & 1)<<6 | (h>>6 & 1)<<7 | (h>>3 & 7)<<1 | (h>>2 & 1)<<5)
            return (2,'j',pc+signed(imm,12))
        if h & 0xe003 == 0x4000: # C.LW
            return (2,'lw',8+(h>>2 & 7),8+(h>>7 & 7), (h>>10 & 7)<<3 | (h>>6 & 1)<<2 | (h>>5 & 1)<<6)
        if h & 0xf003 == 0x0002 and h>>7 & 31 and not (h>>12 & 1):
            return (2,'slli',h>>7 & 31,h>>2 & 31)
        if h & 0xfc63 == 0x8c41: # C.OR
            return (2,'or',8+(h>>7 & 7),8+(h>>2 & 7))
        raise ValueError('unsupported compressed instruction at %#x' % pc)
    check(len(data) >= 4, 'truncated')
    w = int.from_bytes(data[:4], 'little')
    op, rd, f, rs1, rs2 = w & 127, w>>7 & 31, w>>12 & 7, w>>15 & 31, w>>20 & 31
    if op == 3 and f == 2: return (4,'lw',rd,rs1,signed(w>>20,12))
    if op == 0x33 and f == 6 and w>>25 == 0: return (4,'or3',rd,rs1,rs2)
    raise ValueError('unsupported instruction at %#x' % pc)

def contract(data):
    rows = {}
    for start, end in ((0x18cde,0x18cec),(0x18d66,0x18d78)):
        pc = start
        while pc < end:
            i = decode(pc,data[pc-0x8000:pc-0x8000+4]); rows[pc] = i; pc += i[0]
        check(pc == end, 'instruction boundary mismatch')
    check(rows == EXPECTED, 'instruction fields differ')
    return rows

def interpret(rows, values, mem):
    r = [0]*32
    for reg, val in zip((10,11,12,14,15,16),values): r[reg] = val
    pc = 0x18cde
    for _ in range(15):
        if pc == 0x18cec: return [r[x] for x in (10,11,12,14,15,16)]
        check(pc in rows, 'unexpected control flow')
        i = rows[pc]; nxt = pc+i[0]; op = i[1]
        if op == 'bnez':
            if r[i[2]]: nxt = i[3]
        elif op == 'j': nxt = i[2]
        elif op == 'lw': r[i[2]] = mem.read((r[i[3]]+i[4])&MASK,4)
        elif op == 'slli': r[i[2]] = (r[i[2]] << i[3]) & MASK
        elif op == 'or': r[i[2]] |= r[i[3]]
        elif op == 'or3': r[i[2]] = r[i[3]] | r[i[4]]
        else: raise ValueError('unexpected op')
        pc = nxt
    raise ValueError('step limit')

def compile_model(cpp, optimized, mutant=False):
    build = HERE/'build'/'branch_new'; build.mkdir(parents=True,exist_ok=True)
    name = ('cpp' if cpp else 'c') + ('_O2' if optimized else '_Od') + ('_mut' if mutant else '')
    dll = build/(name+'.dll'); batch = build/(name+'.cmd')
    args = ['/nologo','/LD','/W4','/WX','/O2' if optimized else '/Od', '/TP' if cpp else '/TC', '/std:c++17' if cpp else '/std:c11']
    if mutant: args += ['/DMUTANT_REORDER']
    args += ['"'+str(HERE/'branch_model.c')+'"','/Fe:"'+str(dll)+'"','/Fo:"'+str(build/(name+'.obj'))+'"','/link','/INCREMENTAL:NO']
    batch.write_text('@echo off\ncall "'+VCVARS+'" >nul && cl '+' '.join(args)+'\nexit /b %errorlevel%\n',encoding='ascii')
    subprocess.run(['cmd.exe','/d','/c',str(batch)],cwd=str(build),check=True)
    lib = ctypes.CDLL(str(dll)); lib.branch_model.argtypes = [ctypes.POINTER(ctypes.c_uint32),READ,ctypes.c_void_p]; lib.branch_model.restype = None
    return lib

def invoke(lib, values, mem):
    @READ
    def read(_ctx, address, size): return mem.read(address,size)
    r = (ctypes.c_uint32*6)(*values); lib.branch_model(r,read,None); return list(r)

def main():
    data = BIN.read_bytes(); check(hashlib.sha256(data).hexdigest()==PIN,'BIN SHA mismatch'); rows = contract(data)
    for pc in rows:
        bad = bytearray(data); bad[pc-0x8000] ^= 1
        try: contract(bad)
        except ValueError: pass
        else: raise ValueError('mutation accepted at %#x'%pc)
    for raw in (b'',b'\x03\xa0',b'\x00\x00'):
        try: decode(0,raw)
        except ValueError: pass
        else: raise ValueError('bad instruction accepted')
    libs = [compile_model(c,o) for c in (False,True) for o in (False,True)]
    mutants = [compile_model(False,o,True) for o in (False,True)]
    rng=random.Random(0x18cde); count=0; detected=[False]*len(mutants)
    for a5,delta,a2 in itertools.product((0,0xffffff00,0xfffffe7e,0x18b6c,0x40000000),(-384,-380,-2,0,2,4,384),(0,1,0x80000000,0xffffffff)):
        addr=(a5+384)&MASK; a1=(addr+delta)&MASK
        initial={(addr+i)&MASK:rng.randrange(256) for i in range(-400,410)}
        values=[rng.getrandbits(32),a1,a2,rng.getrandbits(32),a5,0xdeadbeef]
        oracle=Memory(initial); expected=interpret(rows,values,oracle)
        order=[('R',(a1+(4 if a2 else 0))&MASK,4),('R',addr,4)]
        check([t[:3] for t in oracle.trace]==order,'read order')
        check(expected[5]==(oracle.trace[1][3] if a2 else 0xdeadbeef),'a6 path')
        for lib in libs:
            mem=Memory(initial); out=invoke(lib,values,mem)
            check((out,mem.trace,mem.data)==(expected,oracle.trace,oracle.data),'model mismatch')
        for j,lib in enumerate(mutants):
            mem=Memory(initial); out=invoke(lib,values,mem)
            if (out,mem.trace,mem.data)!=(expected,oracle.trace,oracle.data): detected[j]=True
        count+=1
    check(all(detected),'negative C mutant escaped')
    print('PASS: BIN SHA, 13 decoded instructions and mutations, %d cases x C11/C++17 /Od,/O2, negative mutants detected' % count)
if __name__=='__main__': main()
