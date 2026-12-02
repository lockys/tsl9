#!/usr/bin/env python3
"""Offline bounded RV32 decode/interpreter versus independent callback C model."""
import ctypes
import hashlib
import itertools
from pathlib import Path
import random
import subprocess

HERE = Path(__file__).resolve().parent
BIN = HERE.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
VCVARS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
MASK = 0xffffffff

def check(condition, msg):
    if not condition: raise ValueError(msg)

def signed(n, bits):
    return n - (1 << bits) if n & (1 << (bits-1)) else n

def decode(data):
    check(len(data) >= 2, 'truncated')
    h = int.from_bytes(data[:2], 'little')
    if h & 3 != 3:
        if h & 0xec03 == 0x8801:  # c.andi
            r = 8 + ((h >> 7) & 7)
            return (2, 'andi', r, r, signed(((h >> 12) & 1)*32 + ((h >> 2) & 31), 6))
        if h & 0xfc63 == 0x8c41:  # c.or, compact registers
            d, s = 8 + ((h >> 7) & 7), 8 + ((h >> 2) & 7)
            return (2, 'or', d, d, s)
        raise ValueError('unsupported compressed')
    check(len(data) >= 4, 'truncated')
    w = int.from_bytes(data[:4], 'little')
    op, d, f, a, b = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31
    if op == 3 and f in (2, 4):
        return (4, 'lw' if f == 2 else 'lbu', d, a, signed(w >> 20, 12))
    if op == 0x23 and f in (0, 2):
        return (4, 'sb' if f == 0 else 'sw', b, a, signed(((w >> 25) << 5) | d, 12))
    raise ValueError('unsupported instruction')

EXPECTED = {
    0x18cec:(4,'sw',14,15,384), 0x18cf0:(4,'lbu',14,11,10),
    0x18cf4:(2,'andi',14,14,15), 0x18cf6:(4,'sb',14,11,10),
    0x18cfa:(4,'lw',12,15,388), 0x18cfe:(2,'andi',12,12,-16),
    0x18d00:(4,'sw',12,15,388), 0x18d04:(4,'lw',12,15,388),
    0x18d08:(2,'or',14,14,12), 0x18d0a:(4,'sw',14,15,388),
}

def contract(data):
    pc, rows = 0x18cec, {}
    while pc < 0x18d0e:
        rows[pc] = decode(data[pc-0x8000:pc-0x8000+4])
        pc += rows[pc][0]
    check(pc == 0x18d0e and rows == EXPECTED, 'instruction contract mismatch')
    return rows

class Memory:
    def __init__(self, data): self.data, self.trace = dict(data), []
    def read(self, addr, size):
        value = sum(self.data.get((addr+i)&MASK, 0) << (8*i) for i in range(size))
        self.trace.append(('R', addr, size, value))
        return value
    def write(self, addr, size, value):
        value &= (1 << (size*8))-1
        self.trace.append(('W', addr, size, value))
        for i in range(size): self.data[(addr+i)&MASK] = (value >> (8*i)) & 255

def interpret(rows, a1, a5, a4, mem):
    r = [0]*32
    r[11], r[15], r[14] = a1, a5, a4
    for pc in sorted(rows):
        _, op, d, a, b = rows[pc]
        if op in ('sw', 'sb'): mem.write((r[a]+b)&MASK, 4 if op == 'sw' else 1, r[d])
        elif op in ('lw', 'lbu'): r[d] = mem.read((r[a]+b)&MASK, 4 if op == 'lw' else 1)
        elif op == 'andi': r[d] = r[a] & (b & MASK)
        elif op == 'or': r[d] = r[a] | r[b]
        else: raise ValueError('invalid op')
    return [r[12], r[14]]

READ = ctypes.CFUNCTYPE(ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32)
WRITE = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32)
def invoke(lib, a1, a5, a4, memory):
    @READ
    def rd(_, addr, size): return memory.read(addr, size)
    @WRITE
    def wr(_, addr, size, value): memory.write(addr, size, value)
    out = (ctypes.c_uint32 * 2)()
    lib.tail_model(a1, a5, a4, rd, wr, None, out)
    return list(out)

def build(cpp, opt, mutant=False):
    directory = HERE / 'tail_build'
    directory.mkdir(exist_ok=True)
    name = 'tail_%s_%s%s' % ('cpp' if cpp else 'c', opt, '_mutant' if mutant else '')
    dll = directory / (name+'.dll')
    options = ['/nologo', '/LD', '/W4', '/WX', '/'+opt, '/TP' if cpp else '/TC',
               '/std:c++17' if cpp else '/std:c11']
    if mutant: options.append('/DTAIL_MUTANT')
    options += ['"'+str(HERE/'tail_model.c')+'"', '/Fe:"'+str(dll)+'"',
                '/Fo:"'+str(directory/(name+'.obj'))+'"', '/link', '/INCREMENTAL:NO']
    cmd = directory / (name+'.cmd')
    cmd.write_text('@echo off\ncall "'+VCVARS+'" >nul && cl '+' '.join(options)+'\nexit /b %errorlevel%\n', encoding='ascii')
    subprocess.run(['cmd.exe','/d','/c',str(cmd)], cwd=str(directory), check=True)
    lib = ctypes.CDLL(str(dll))
    lib.tail_model.argtypes = [ctypes.c_uint32,ctypes.c_uint32,ctypes.c_uint32,READ,WRITE,ctypes.c_void_p,ctypes.POINTER(ctypes.c_uint32)]
    lib.tail_model.restype = None
    return lib

def main():
    data = BIN.read_bytes()
    check(hashlib.sha256(data).hexdigest() == PIN, 'BIN SHA mismatch')
    rows = contract(data)
    for pc in rows:
        bad = bytearray(data); bad[pc-0x8000] ^= 1
        try: contract(bad)
        except ValueError: continue
        raise ValueError('mutation accepted at %#x' % pc)
    for sample in (b'', b'\x03\xa6', b'\x00\x00'):
        try: decode(sample)
        except ValueError: continue
        raise ValueError('invalid encoding accepted')
    libs = [build(cpp, opt) for cpp in (False,True) for opt in ('Od','O2')]
    mutants = [build(False, opt, True) for opt in ('Od','O2')]
    rng = random.Random(0x18cec)
    count = 0
    for a5, delta, a4 in itertools.product((0x40000000,0xfffffe7c,0xfffffe7d,0xfffffff8,0x18b6c), range(-12,9), (0,1,0xffffffff,0x12345678)):
        addr = (a5+384)&MASK
        a1 = (addr+delta-10)&MASK
        initial = {(addr+i)&MASK:rng.randrange(256) for i in range(-24,32)}
        oracle = Memory(initial); expected = interpret(rows,a1,a5,a4,oracle)
        for lib in libs:
            mem = Memory(initial); got = invoke(lib,a1,a5,a4,mem)
            check((got,mem.trace,mem.data)==(expected,oracle.trace,oracle.data), 'differential mismatch')
        check([x[:3] for x in oracle.trace] == [('W',addr,4),('R',(a1+10)&MASK,1),('W',(a1+10)&MASK,1),('R',(a5+388)&MASK,4),('W',(a5+388)&MASK,4),('R',(a5+388)&MASK,4),('W',(a5+388)&MASK,4)], 'trace order')
        count += 1
    # The entry store must precede the overlapping byte load, which must precede its store.
    m = Memory({}); out = interpret(rows,90, (100-384)&MASK, 0x123456ab,m)
    check(m.trace[1] == ('R',100,1,0xab) and m.trace[2] == ('W',100,1,0x0b), 'alias witness')
    for mutant in mutants:
        m = Memory({}); invoke(mutant,90,(100-384)&MASK,0x123456ab,m)
        check(m.trace != interpret_trace(rows), 'cached read mutant survived')
    print('PASS: pinned BIN, 10 instructions, 10 mutations; %d cases x C/C++ Od/O2; 2 semantic mutants rejected' % count)

def interpret_trace(rows):
    m = Memory({}); interpret(rows,90,(100-384)&MASK,0x123456ab,m)
    return m.trace

if __name__ == '__main__': main()
