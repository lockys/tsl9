#!/usr/bin/env python3
"""Finite RV32 decoder against compiled host callback; no assert dependence."""
import ctypes as C
import hashlib
import os
from pathlib import Path
import random
import subprocess
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
MASK = 0xffffffff
START = 0x16b7c
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'


def check(ok, why):
    if not ok: raise ValueError(why)


def sx(v, bits):
    return v - (1 << bits) if v & (1 << (bits-1)) else v


def decode(data):
    rows, i = [], 0
    while i < len(data):
        check(i + 2 <= len(data), 'truncated halfword')
        h = int.from_bytes(data[i:i+2], 'little')
        pc = START+i
        if h & 3 != 3:
            rd = (h >> 7) & 31
            imm = sx(((h >> 2) & 31) | ((h >> 7) & 32), 6)
            check((h & 3) == 1 and rd != 0, 'unsupported compressed')
            if h >> 13 == 2: rows.append(('addi', rd, 0, imm, pc, 2))
            elif h >> 13 == 0: rows.append(('addi', rd, rd, imm, pc, 2))
            else: raise ValueError('unsupported compressed')
            i += 2
            continue
        check(i+4 <= len(data), 'truncated word')
        w = int.from_bytes(data[i:i+4], 'little')
        op, rd, f, rs1, rs2 = w & 127, (w >> 7)&31, (w >> 12)&7, (w >> 15)&31, (w >> 20)&31
        if op == 3 and f == 4:
            rows.append(('lbu', rd, rs1, sx(w >> 20, 12), pc, 4))
        elif op == 0x13 and f == 7:
            rows.append(('andi', rd, rs1, sx(w >> 20, 12), pc, 4))
        elif op == 0x63 and f == 6:
            imm = ((w >> 31) << 12) | (((w >> 7)&1) << 11) | (((w >> 25)&63) << 5) | (((w >> 8)&15) << 1)
            rows.append(('bltu', rs1, rs2, (pc + sx(imm, 13)) & MASK, pc, 4))
        else: raise ValueError('unsupported word')
        i += 4
    return rows


EXPECTED = [('lbu',15,10,11,0x16b7c,4), ('addi',14,0,1,0x16b80,2),
            ('addi',15,15,-1,0x16b82,2), ('andi',15,15,255,0x16b84,4),
            ('bltu',14,15,0x16c6c,0x16b88,4)]


def oracle(rows, initial, memory):
    check(len(initial) == 32 and initial[0] == 0 and all(type(x) is int and 0 <= x <= MASK for x in initial), 'invalid registers')
    r = initial[:]; events = []; pc = START
    for op, a, b, imm, pos, size in rows:
        check(pc == pos, 'non-sequential window')
        pc = (pc + size) & MASK
        if op == 'lbu':
            addr = (r[b] + imm) & MASK
            check(addr in memory, 'synthetic read missing')
            r[a] = memory[addr]; events.append((addr, 1, r[a]))
        elif op == 'addi': r[a] = (r[b] + imm) & MASK
        elif op == 'andi': r[a] = r[b] & (imm & MASK)
        elif op == 'bltu':
            if r[a] < r[b]: pc = imm
        r[0] = 0
    return r, pc, events


class State(C.Structure):
    _fields_ = [('r', C.c_uint32 * 32), ('pc', C.c_uint32)]

READ = C.CFUNCTYPE(C.c_uint8, C.c_void_p, C.c_uint32)


def compile_model(tmp, name, cpp, define=''):
    vc = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
    dll = Path(tmp) / (name + '.dll')
    flags = '/TP /std:c++17' if cpp else '/TC /std:c11'
    cmd = f'call "{vc}" >nul && cl /nologo /W4 /WX /LD {flags} {define} "{HERE / "entry.c"}" /link /OUT:"{dll}"'
    batch = Path(tmp) / (name + '.cmd')
    batch.write_text('@echo off\n' + cmd + '\n', encoding='utf-8')
    env = os.environ.copy()
    env.update(TMP=str(tmp), TEMP=str(tmp))
    subprocess.run(['cmd.exe', '/d', '/c', str(batch)], cwd=tmp, env=env, check=True)
    lib = C.CDLL(str(dll)); lib.entry.argtypes = [C.POINTER(State), READ, C.c_void_p]; lib.entry.restype = None
    return lib


def run(lib, regs, memory):
    state = State((C.c_uint32 * 32)(*regs), START); events = []
    @READ
    def read(_ctx, addr):
        value = memory.get(addr, 0x5a)
        events.append((addr, 1, value))
        return value
    lib.entry(C.byref(state), read, None)
    return list(state.r), state.pc, events


def main():
    image = BIN.read_bytes()
    check(hashlib.sha256(image).hexdigest() == PIN, 'BIN digest mismatch')
    data = image[START-0x8000:0x16b8c-0x8000]
    rows = decode(data)
    check(rows == EXPECTED, f'instruction mismatch: {rows}')
    for bad in (data[:-1], b'\0\0' + data[2:]):
        try: decode(bad)
        except ValueError: pass
        else: raise ValueError('invalid instruction accepted')
    # Valid instruction mutation: lbu offset 11 -> 12, decoded from modified copy only.
    mutated = bytearray(data); mutated[2] += 0x10
    changed = decode(mutated)
    check(changed != rows and changed[0][3] == 12, 'mutation not decoded')
    with RetryingTempDirectory() as tmp:
        libs = []
        try:
            for name, cpp, define in (('model_c', False, ''), ('model_cpp', True, ''),
                                      ('bad_offset', False, '/DBAD_OFFSET'),
                                      ('bad_value', False, '/DBAD_VALUE'),
                                      ('bad_branch', False, '/DBAD_BRANCH')):
                libs.append(compile_model(tmp, name, cpp, define))
            check_cases(rows, changed, libs[:2], libs[2:])
        finally:
            kernel = C.WinDLL('kernel32', use_last_error=True)
            kernel.FreeLibrary.argtypes = [C.c_void_p]; kernel.FreeLibrary.restype = C.c_int
            for lib in reversed(libs):
                if not kernel.FreeLibrary(lib._handle): raise C.WinError(C.get_last_error())


class RetryingTempDirectory(tempfile.TemporaryDirectory):
    def cleanup(self):
        for attempt in range(20):
            try: return super().cleanup()
            except PermissionError:
                if attempt == 19: raise
                time.sleep(0.1)


def check_cases(rows, changed, models, negatives):
    rng = random.Random(4160)
    cases = []
    # Addresses exercise wrap and aliases with code, entry, branch and arbitrary space.
    for base in (0, 0xfffffff4, 0xfffffff5, 0xffffffff, START-11, 0x16c6c-11, 0x20000000):
        for tag in range(256):
            regs = [rng.getrandbits(32) for _ in range(32)]; regs[0] = 0; regs[10] = base
            addr = (base+11) & MASK
            memory = {addr: tag, (addr+1)&MASK: tag ^ 0xff}
            cases.append((regs, memory))
    caught = [0, 0, 0]; mutation_caught = 0
    for regs, memory in cases:
        expected = oracle(rows, regs, memory)
        for model in models: check(run(model, regs, memory) == expected, 'compiled differential mismatch')
        for i, model in enumerate(negatives):
            if run(model, regs, memory) != expected: caught[i] += 1
        changed_result = oracle(changed, regs, memory)
        if changed_result != expected:
            mutation_caught += 1
            check(changed_result[2][0][0] == (expected[2][0][0]+1) & MASK, 'mutated address mismatch')
            for model in models: check(run(model, regs, memory) != changed_result, 'mutated oracle accepted')
    check(caught == [1792, 1792, 7] and mutation_caught == 1792, 'negative control count mismatch')
    print(f'PASS {len(cases)} cases x C11/C++17; compiled negative detections {caught}; instruction mutation {mutation_caught}')


if __name__ == '__main__': main()
