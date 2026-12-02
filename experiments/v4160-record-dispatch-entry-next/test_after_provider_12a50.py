#!/usr/bin/env python3
"""Finite bitfield decoder and differential execution of 12a50..12a5d."""
import sys
sys.dont_write_bytecode = True
import ctypes as C
import hashlib
import random
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
MASK = 0xffffffff
START, END = 0x12a50, 0x12a5e

def need(ok, msg):
    if not ok: raise ValueError(msg)

def sx(v, n): return v - (1 << n) if v & (1 << (n-1)) else v

def decode(code):
    out = []
    i = 0
    while i < len(code):
        need(i+2 <= len(code), 'truncated halfword')
        h = int.from_bytes(code[i:i+2], 'little')
        pc = START+i
        if h & 3 != 3:
            need(h & 3 == 0 and h >> 13 == 0, 'unsupported compressed opcode')
            rd = 8 + ((h >> 2) & 7)
            imm = (((h >> 11) & 3) << 4) | (((h >> 7) & 15) << 6) | (((h >> 6) & 1) << 2) | (((h >> 5) & 1) << 3)
            need(imm != 0, 'reserved c.addi4spn')
            out.append((pc, 2, 'addi', rd, 2, imm)); i += 2
        else:
            need(i+4 <= len(code), 'truncated word')
            w = int.from_bytes(code[i:i+4], 'little'); op = w & 127; rd = (w >> 7) & 31
            if op == 0x37:
                out.append((pc, 4, 'lui', rd, w & 0xfffff000))
            elif op == 0x13 and (w >> 12) & 7 == 0:
                out.append((pc, 4, 'addi', rd, (w >> 15) & 31, sx(w >> 20, 12)))
            elif op == 0x6f:
                imm = ((w >> 31) << 20) | (((w >> 21) & 1023) << 1) | (((w >> 20) & 1) << 11) | (((w >> 12) & 255) << 12)
                out.append((pc, 4, 'jal', rd, sx(imm, 21)))
            else: raise ValueError('unsupported wide opcode')
            i += 4
    return out

def execute(rows, regs, memory):
    r = list(regs); r[0] = 0; pc = START; events = []
    for row in rows:
        at, size, op, rd, *args = row
        need(pc == at, 'unexpected control flow')
        nextpc = (pc + size) & MASK
        if op == 'lui': value = args[0]
        elif op == 'addi': value = (r[args[0]] + args[1]) & MASK
        elif op == 'jal': value, nextpc = nextpc, (pc + args[0]) & MASK
        else: raise ValueError('bad operation')
        if rd: r[rd] = value
        pc = nextpc
    return (tuple(r), pc, events, memory)

class State(C.Structure):
    _fields_ = [('r', C.c_uint32 * 32), ('pc', C.c_uint32)]
MEM = C.CFUNCTYPE(C.c_uint32, C.c_void_p, C.c_uint32, C.c_uint32, C.c_uint32, C.c_uint32)

def build(tmp, cpp):
    vc = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
    dll = Path(tmp) / ('provider_cpp.dll' if cpp else 'provider_c.dll')
    batch = Path(tmp) / ('provider_cpp.cmd' if cpp else 'provider_c.cmd')
    flags = '/TP /std:c++17' if cpp else '/TC /std:c11'
    batch.write_text(f'@echo off\ncall "{vc}" >nul && cl /nologo /W4 /WX /LD {flags} "{HERE / "after_provider_12a50.c"}" /link /OUT:"{dll}"\n')
    subprocess.run(['cmd.exe', '/d', '/c', str(batch)], cwd=tmp, check=True)
    lib = C.CDLL(str(dll)); lib.after_provider_12a50.argtypes = [C.POINTER(State), MEM, C.c_void_p]; lib.after_provider_12a50.restype = None
    return lib

def run():
    image = BIN.read_bytes()
    need(len(image) == 76800 and hashlib.sha256(image).hexdigest() == PIN, 'whole BIN pin')
    code = image[START-0x8000:END-0x8000]; rows = decode(code)
    need(rows == [(START,4,'lui',10,0x40006000),(0x12a54,2,'addi',11,2,12),(0x12a56,4,'addi',10,10,1024),(0x12a5a,4,'jal',1,0x624a)], 'decoded instructions')
    for bad in (code[:-1], b'\0\0'+code[2:], code[:6]+b'\x73\0\0\0'+code[10:]):
        try: decode(bad)
        except ValueError: continue
        raise ValueError('unsupported or truncated instruction accepted')
    # Valid encoding changes must change the decoded fields, not be silently whitelisted.
    variants = []
    for index, bit in ((4,4),(8,16),(12,1)):
        altered = bytearray(code); altered[index] ^= bit
        variant = decode(altered); need(variant != rows, 'valid field mutation ignored'); variants.append(variant)
    rng = random.Random(0x12a50)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        libs = [build(tmp, cpp) for cpp in (False, True)]
        for case in range(2000):
            regs = [rng.getrandbits(32) for _ in range(32)]; regs[0] = 0
            regs[2] = [0, 0xfffffff8, 0xffffffff, 0x40005ff4, 0x400063f4, rng.getrandbits(32)][case % 6]
            # Shared sparse memory includes stack, device-looking addresses, and wrap aliases.
            mem = {((base+j)&MASK): rng.randrange(256) for base in (regs[2], (regs[2]+12)&MASK, 0x40006000, 0x40006400, 0xffffffff) for j in range(8)}
            expected = execute(rows, regs, mem.copy())
            for lib in libs:
                actual_mem = mem.copy(); events = []
                @MEM
                def callback(_ctx, addr, width, write, value):
                    if write:
                        for j in range(width): actual_mem[(addr+j)&MASK] = (value >> (8*j)) & 255
                    else: value = sum(actual_mem.get((addr+j)&MASK,0) << (8*j) for j in range(width))
                    events.append ( (addr,width,write,value) ); return value
                state = State((C.c_uint32*32)(*regs), START)
                lib.after_provider_12a50(C.byref(state), callback, None)
                got = (tuple(state.r), state.pc, events, actual_mem)
                need(got == expected, f'differential case {case}')
                if case == 0:
                    for variant in variants:
                        need(got != execute(variant, regs, mem.copy()), 'semantic negative undetected')
        kernel = C.WinDLL('kernel32', use_last_error=True); kernel.FreeLibrary.argtypes = [C.c_void_p]; kernel.FreeLibrary.restype = C.c_int
        for lib in libs: need(kernel.FreeLibrary(lib._handle) != 0, 'FreeLibrary')
    print('PASS: pinned image, bitfield decode, actual C semantic negatives, 2000 C11/C++17 cases')

if __name__ == '__main__': run()
