#!/usr/bin/env python3
"""Bounded RV32 field decoder/interpreter; shared byte memory, no firmware execution."""
import ctypes
import hashlib
import itertools
from pathlib import Path
import random
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
VCVARS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
MASK = 0xffffffff

def check(ok, message):
    if not ok:
        raise ValueError(message)

def signed(x, n):
    return x - (1 << n) if x & (1 << (n-1)) else x

def decode(pc, data):
    check(len(data) >= 2, 'truncated instruction')
    h = int.from_bytes(data[:2], 'little')
    if h & 3 != 3:
        # C.ADD, q=2, funct4=9, nonzero rd and rs2.
        rd, rs2 = (h >> 7) & 31, (h >> 2) & 31
        if h & 0xf003 == 0x9002 and rd and rs2:
            return (2, 'add', rd, rd, rs2)
        # C.ANDI, q=1, funct3=4, bits 11:10=10.
        if h & 0xec03 == 0x8801:
            imm = signed(((h >> 12) & 1) << 5 | ((h >> 2) & 31), 6)
            r = 8 + ((h >> 7) & 7)
            return (2, 'andi', r, r, imm)
        raise ValueError('unsupported compressed instruction %#x' % pc)
    check(len(data) >= 4, 'truncated instruction')
    w = int.from_bytes(data[:4], 'little')
    op, rd, f, rs1, rs2 = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31
    if op == 0x13 and f == 1 and w >> 25 == 0:
        return (4, 'slli', rd, rs1, rs2)
    if op == 3 and f in (2, 4):
        return (4, 'lw' if f == 2 else 'lbu', rd, rs1, signed(w >> 20, 12))
    if op == 0x23 and f == 2:
        return (4, 'sw', rs2, rs1, signed(((w >> 25) << 5) | rd, 12))
    raise ValueError('unsupported instruction %#x' % pc)

EXPECTED = {
    0x18cc6:(4,'slli',15,13,4), 0x18cca:(2,'add',15,15,10),
    0x18ccc:(4,'lw',14,15,384), 0x18cd0:(2,'andi',14,14,1),
    0x18cd2:(4,'sw',14,15,384), 0x18cd6:(4,'lbu',12,11,8),
    0x18cda:(4,'lbu',10,11,9),
}

def contract(data):
    pc, rows = 0x18cc6, {}
    while pc < 0x18cde:
        off = pc - 0x8000
        ins = decode(pc, data[off:off+4])
        rows[pc] = ins
        pc += ins[0]
    check(pc == 0x18cde and rows == EXPECTED, 'decoded contract mismatch')
    return rows

class Memory:
    def __init__(self, values):
        self.data = dict(values)
        self.trace = []
    def read(self, address, size):
        value = sum(self.data.get((address+i)&MASK, 0) << (8*i) for i in range(size))
        self.trace.append(('R', address, size, value))
        return value
    def write(self, address, size, value):
        self.trace.append(('W', address, size, value))
        for i in range(size):
            self.data[(address+i)&MASK] = (value >> (8*i)) & 255

def interpret(rows, base, source, bank, memory):
    r = [0]*32
    r[10], r[11], r[13] = base, source, bank
    pc = 0x18cc6
    while pc != 0x18cde:
        check(pc in rows, 'outside bounded instruction region')
        width, op, d, a, v = rows[pc]
        if op == 'slli': r[d] = (r[a] << v) & MASK
        elif op == 'add': r[d] = (r[a] + r[v]) & MASK
        elif op == 'andi': r[d] = r[a] & (v & MASK)
        elif op in ('lw', 'lbu'): r[d] = memory.read((r[a]+v)&MASK, 4 if op == 'lw' else 1)
        elif op == 'sw': memory.write((r[a]+v)&MASK, 4, r[d])
        else: raise ValueError('invalid operation')
        r[0] = 0
        pc += width
    return [r[15], r[14], r[12], r[10]]

READ = ctypes.CFUNCTYPE(ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32)
WRITE = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32)
def invoke(lib, base, source, bank, memory):
    @READ
    def read(_ctx, address, size):
        return memory.read(address, size)
    @WRITE
    def write(_ctx, address, size, value):
        memory.write(address, size, value)
    out = (ctypes.c_uint32 * 4)()
    lib.next_fragment(base, source, bank, read, write, None, out)
    return list(out)

def compile_model(cpp):
    build = HERE / 'build'
    build.mkdir(exist_ok=True)
    name = 'next_fragment_cpp' if cpp else 'next_fragment_c'
    dll = build / (name + '.dll')
    opts = ['/nologo','/LD','/W4','/WX','/O2', '/TP' if cpp else '/TC', '/std:c++17' if cpp else '/std:c11',
            '"'+str(HERE / 'next_fragment.c')+'"', '/Fe:"'+str(dll)+'"', '/Fo:"'+str(build / (name+'.obj'))+'"', '/link','/INCREMENTAL:NO']
    batch = build / (name+'.cmd')
    batch.write_text('@echo off\ncall "'+VCVARS+'" >nul && cl '+' '.join(opts)+'\nexit /b %errorlevel%\n', encoding='ascii')
    subprocess.run(['cmd.exe','/d','/c',str(batch)], cwd=str(build), check=True)
    lib = ctypes.CDLL(str(dll))
    lib.next_fragment.argtypes = [ctypes.c_uint32,ctypes.c_uint32,ctypes.c_uint32,READ,WRITE,ctypes.c_void_p,ctypes.POINTER(ctypes.c_uint32)]
    lib.next_fragment.restype = None
    return lib

def main():
    data = BIN.read_bytes()
    check(hashlib.sha256(data).hexdigest() == PIN, 'BIN SHA mismatch')
    rows = contract(data)
    for pc in rows:
        bad = bytearray(data)
        bad[pc - 0x8000] ^= 1
        try: contract(bad)
        except ValueError: pass
        else: raise ValueError('tampered instruction accepted %#x' % pc)
    for sample in (b'', b'\x93\x97', b'\x00\x00'):
        try: decode(0, sample)
        except ValueError: pass
        else: raise ValueError('invalid instruction accepted')
    libs = [compile_model(False), compile_model(True)]
    rng = random.Random(0x18cc6)
    count = 0
    for base, bank, delta, word in itertools.product(
            (0x40000000, 0xfffffe80, 0xfffffff0, 0x18b46),
            (0,1,2,0xffffffff), (-10,-9,-8,-7,-6,-5,0,100),
            (0,1,0xffffffff,0x12345678)):
        addr = (base + (bank << 4) + 384) & MASK
        source = (addr + delta) & MASK
        initial = {((addr+i)&MASK): rng.randrange(256) for i in range(-16, 120)}
        for i in range(4): initial[(addr+i)&MASK] = (word >> (8*i)) & 255
        oracle = Memory(initial)
        result = interpret(rows, base, source, bank, oracle)
        for lib in libs:
            mem = Memory(initial)
            got = invoke(lib, base, source, bank, mem)
            check((got,mem.trace,mem.data) == (result,oracle.trace,oracle.data), 'differential mismatch')
        check([x[:3] for x in oracle.trace] == [('R',addr,4),('W',addr,4),('R',(source+8)&MASK,1),('R',(source+9)&MASK,1)], 'order mismatch')
        count += 1
    # Explicit witness: reading bytes before the word store would see FF, not 01/00.
    mem = Memory({100+i:255 for i in range(4)})
    result = interpret(rows, (100-384)&MASK, 92, 0, mem)
    check(result[2:] == [1,0], 'alias witness failed')
    print('PASS: pinned BIN, 7 decoded instructions, 7 mutations and invalid encodings rejected; %d cases x C11/C++17, shared-memory alias/order witness' % count)

if __name__ == '__main__':
    main()
