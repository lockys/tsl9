#!/usr/bin/env python3
"""Offline bounded instruction interpreter vs compiled host C/C++ callback model."""
import ctypes
import hashlib
import itertools
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
VCVARS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
MASK = 0xffffffff
RET = 0xdeadb000


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sx(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def decode(pc, raw):
    h = int.from_bytes(raw[:2], 'little')
    if h & 3 != 3:
        q, f, rd = h & 3, h >> 13, (h >> 7) & 31
        if q == 0 and f == 2:  # c.lw
            return (2, 'lw', 8 + ((h >> 2) & 7), 8 + ((h >> 7) & 7), ((h >> 10) & 7) * 8 + ((h >> 6) & 1) * 4 + ((h >> 5) & 1) * 64)
        if q == 1 and f == 2 and rd:  # c.li
            return (2, 'addi', rd, 0, sx(((h >> 12) & 1) * 32 + ((h >> 2) & 31), 6))
        if q == 1 and f == 5:  # c.j
            d = ((h>>12)&1)<<11 | ((h>>11)&1)<<4 | ((h>>9)&3)<<8 | ((h>>8)&1)<<10 | ((h>>7)&1)<<6 | ((h>>6)&1)<<7 | ((h>>3)&7)<<1 | ((h>>2)&1)<<5
            return (2, 'j', pc + sx(d, 12))
        if h == 0x8082:
            return (2, 'ret')
        if q == 2 and f == 4 and not (h & 0x1000) and rd and ((h >> 2) & 31):
            return (2, 'addi', rd, (h >> 2) & 31, 0)  # c.mv
        raise ValueError('unknown compressed instruction at %#x' % pc)
    check(len(raw) >= 4, 'short wide instruction')
    w = int.from_bytes(raw[:4], 'little')
    op, rd, f, rs1, rs2 = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31
    if op == 0x13 and f == 1 and w >> 25 == 0:
        return (4, 'slli', rd, rs1, rs2)
    if op == 0x63 and f in (4, 5):
        d = ((w>>31)&1)<<12 | ((w>>7)&1)<<11 | ((w>>25)&63)<<5 | ((w>>8)&15)<<1
        return (4, 'blt' if f == 4 else 'bge', rs1, rs2, pc + sx(d, 13))
    raise ValueError('unknown wide instruction at %#x' % pc)


EXPECTED = {
    0x18ca4:(2,'lw',15,10,8), 0x18ca6:(4,'slli',14,15,5), 0x18caa:(4,'blt',14,0,0x18d5e),
    0x18cae:(2,'lw',15,10,8), 0x18cb0:(4,'slli',14,15,4), 0x18cb4:(4,'blt',14,0,0x18d62),
    0x18cb8:(2,'lw',15,10,8), 0x18cba:(2,'addi',13,0,4), 0x18cbc:(4,'slli',14,15,3),
    0x18cc0:(4,'bge',14,0,0x18d5a), 0x18cc4:(2,'addi',13,0,2),
    0x18d5a:(2,'addi',10,13,0), 0x18d5c:(2,'ret'), 0x18d5e:(2,'addi',13,0,0),
    0x18d60:(2,'j',0x18cc6), 0x18d62:(2,'addi',13,0,1), 0x18d64:(2,'j',0x18cc6),
}


def decode_contract(data):
    rows = {}
    for start, end in ((0x18ca4,0x18cc6), (0x18d5a,0x18d66)):
        pc = start
        while pc < end:
            off = pc - 0x8000
            ins = decode(pc, data[off:off+4])
            rows[pc] = ins
            pc += ins[0]
        check(pc == end, 'instruction overlaps boundary')
    check(rows == EXPECTED, 'decoded instruction contract mismatch')
    return rows


def interpret(rows, base, values, stack):
    regs = [0] * 32
    regs[1], regs[2], regs[10] = RET, stack, base
    trace, pc = [], 0x18ca4
    for _ in range(32):
        if pc in (0x18cc6, RET):
            return (regs[13] if pc == 0x18cc6 else regs[10], trace, pc)
        check(pc in rows, 'execution left bounded region')
        ins = rows[pc]
        width, op = ins[:2]
        nextpc = pc + width
        if op == 'lw':
            _, _, rd, rs, imm = ins
            addr = (regs[rs] + imm) & MASK
            check(len(trace) < len(values), 'unexpected read')
            value = values[len(trace)]
            trace.append((addr, value))
            regs[rd] = value
        elif op == 'slli':
            _, _, rd, rs, sh = ins
            regs[rd] = (regs[rs] << sh) & MASK
        elif op == 'addi':
            _, _, rd, rs, imm = ins
            regs[rd] = (regs[rs] + imm) & MASK
        elif op in ('blt', 'bge'):
            _, _, a, b, target = ins
            less = sx(regs[a], 32) < sx(regs[b], 32)
            if less == (op == 'blt'):
                nextpc = target
        elif op == 'j':
            nextpc = ins[2]
        elif op == 'ret':
            nextpc = regs[1] & ~1
        else:
            raise ValueError('invalid interpreter instruction')
        regs[0] = 0
        pc = nextpc
    raise ValueError('instruction limit exceeded')


CALLBACK = ctypes.CFUNCTYPE(ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32)


def invoke(lib, base, values):
    trace = []
    @CALLBACK
    def read(_ctx, address):
        if len(trace) >= len(values):
            trace.append((address, None))
            return 0
        value = values[len(trace)]
        trace.append((address, value))
        return value
    result = lib.select_bank(base, read, None)
    return result, trace, RET if result == 4 else 0x18cc6


def compile_model(name, cpp=False, mutant=False):
    build = HERE / 'build'
    build.mkdir(exist_ok=True)
    dll = build / (name + '.dll')
    options = ['/nologo', '/LD', '/W4', '/WX', '/O2', '/TP' if cpp else '/TC', '/std:c++17' if cpp else '/std:c11']
    if mutant:
        options.append('/DMUTANT_CACHE')
    options += ['"' + str(HERE / 'bank.c') + '"', '/Fe:"' + str(dll) + '"', '/Fo:"' + str(build / (name + '.obj')) + '"', '/link', '/INCREMENTAL:NO']
    command = 'call "' + VCVARS + '" >nul && cl ' + ' '.join(options)
    batch = build / (name + '.cmd')
    batch.write_text('@echo off\n' + command + '\nexit /b %errorlevel%\n', encoding='ascii')
    subprocess.run(['cmd.exe', '/d', '/c', str(batch)], cwd=str(build), check=True)
    lib = ctypes.CDLL(str(dll))
    lib.select_bank.argtypes = [ctypes.c_uint32, CALLBACK, ctypes.c_void_p]
    lib.select_bank.restype = ctypes.c_uint32
    return lib


def main():
    data = BIN.read_bytes()
    check(hashlib.sha256(data).hexdigest() == PIN, 'firmware SHA-256 mismatch')
    rows = decode_contract(data)
    corrupt = bytearray(data)
    corrupt[0x18ca6 - 0x8000 + 2] ^= 0x10
    try:
        decode_contract(corrupt)
    except ValueError:
        pass
    else:
        raise ValueError('instruction bit mutation escaped contract')
    libs = [compile_model('bank_c'), compile_model('bank_cpp', cpp=True)]
    mutant = compile_model('bank_mutant', mutant=True)
    valueset = [0, 1<<26, 1<<27, 1<<28, 0xffffffff, 0x12345678]
    cases = 0
    # base+8 aliases synthetic stack, synthetic return, instruction addresses, and wraps.
    for base, stack in [(0x40000000, 0x20001000), (0xfffffff8, 0), (0xfffffffc, 4), (0x20000ff8, 0x20001000), (0x18c9c, 0x20001000), ((RET-8)&MASK, RET)]:
        for vals in itertools.product(valueset, repeat=3):
            expected = interpret(rows, base, vals, stack)
            for lib in libs:
                check(invoke(lib, base, vals) == expected, 'C/C++ mismatch base=%#x values=%r' % (base, vals))
            cases += 1
    for vals, result, count in [((1<<26, 2, 3), 0, 1), ((1, 1<<27, 3), 1, 2),
                                ((1, 2, 1<<28), 2, 3), ((1, 2, 3), 4, 3)]:
        actual = interpret(rows, 0xfffffff8, vals, 0)
        check(actual == (result, [(0, v) for v in vals[:count]], RET if result == 4 else 0x18cc6),
              'explicit distinct-status outcome/order mismatch')
    witnesses = [(0, 1<<27, 0), (0, 0, 1<<28), (1<<27, 0, 0)]
    for vals in witnesses:
        check(invoke(mutant, 0x40000000, vals) != interpret(rows, 0x40000000, vals, 0x20001000), 'cache mutant survived witness')
    print('PASS: fixed BIN; 17 decoded instructions; bit tamper rejected; %d cases x C11/C++17; 3 cache-mutant witnesses' % cases)


if __name__ == '__main__':
    main()
