#!/usr/bin/env python3
"""Offline exact entry replay; explicit checks remain active under python -O."""
import ctypes as C
import hashlib
import os
from pathlib import Path
import random
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SPAN = '334fb646955deca6721b1bf155c1f142412d996c8d5588da99be2831b0259996'
MASK = 0xffffffff


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sx(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v


def decode(data):
    """Only entry's C.ADDI16SP, C.SWSP, C.MV and JAL; reject all else."""
    out = []
    pc = 0x12a08
    i = 0
    while i < len(data):
        require(i + 2 <= len(data), 'truncated halfword')
        w = int.from_bytes(data[i:i+2], 'little')
        if w & 3 == 3:
            require(i + 4 <= len(data), 'truncated word')
            w = int.from_bytes(data[i:i+4], 'little')
            require(w & 127 == 0x6f, 'unsupported wide instruction')
            imm = ((w >> 31) << 20) | (((w >> 21) & 1023) << 1) | (((w >> 20) & 1) << 11) | (((w >> 12) & 255) << 12)
            out.append(('jal', (w >> 7) & 31, (pc + sx(imm, 21)) & MASK, pc + 4))
            i += 4
        else:
            q, f, rd, rs = w & 3, w >> 13, (w >> 7) & 31, (w >> 2) & 31
            if q == 1 and f == 3 and rd == 2:
                imm = (((w >> 12) & 1) << 9) | (((w >> 6) & 1) << 4) | (((w >> 5) & 1) << 6) | (((w >> 3) & 3) << 7) | (((w >> 2) & 1) << 5)
                require(imm != 0, 'reserved addi16sp')
                out.append(('addi', 2, 2, sx(imm, 10)))
            elif q == 2 and f == 6:
                imm = (((w >> 9) & 15) << 2) | (((w >> 7) & 3) << 6)
                out.append(('sw', rs, 2, imm))
            elif q == 2 and f == 4 and not (w & 0x1000) and rd and rs:
                out.append(('mv', rd, rs))
            else:
                raise ValueError('unsupported compressed instruction')
            i += 2
        pc = 0x12a08 + i
    return out


EXPECTED = [('addi', 2, 2, -48), ('sw', 8, 2, 40), ('sw', 1, 2, 44), ('mv', 8, 10), ('jal', 1, 0x81aa, 0x12a14)]


def oracle(rows, initial, mem):
    r = [0] * 32
    r[2], r[8], r[1], r[10] = initial
    events = []
    pc = 0x12a08
    for row in rows:
        if row[0] == 'addi': r[row[1]] = (r[row[2]] + row[3]) & MASK
        elif row[0] == 'mv': r[row[1]] = r[row[2]]
        elif row[0] == 'sw':
            addr, value = (r[row[2]] + row[3]) & MASK, r[row[1]]
            events.append((addr, 4, value))
            for j in range(4): mem[(addr+j) & MASK] = (value >> (8*j)) & 255
        elif row[0] == 'jal':
            r[row[1]], pc = row[3], row[2]
        else: raise ValueError('bad decoded op')
    return (r[2], r[8], r[1], r[10], pc), events


class State(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in ('sp', 's0', 'ra', 'a0', 'pc')]

CALLBACK = C.CFUNCTYPE(None, C.c_void_p, C.c_uint32, C.c_uint32, C.c_uint32)


def compile_dll(tmp, cpp):
    # vcvars supplies the Windows SDK and host linker without altering the repo.
    vc = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
    dll = Path(tmp) / ('cpp.dll' if cpp else 'c.dll')
    source = str(HERE / 'entry.c')
    flags = '/TP /std:c++17' if cpp else '/TC /std:c11'
    cmd = f'call "{vc}" >nul && cl /nologo /W4 /WX /LD {flags} "{source}" /link /OUT:"{dll}"'
    batch = Path(tmp) / ('build_cpp.cmd' if cpp else 'build_c.cmd')
    batch.write_text('@echo off\n' + cmd + '\n', encoding='utf-8')
    subprocess.run(['cmd.exe', '/d', '/c', str(batch)], cwd=tmp, check=True)
    lib = C.CDLL(str(dll))
    lib.entry.argtypes = [C.POINTER(State), CALLBACK, C.c_void_p]
    lib.entry.restype = None
    return lib


def run():
    image = BIN.read_bytes()
    require(len(image) == 76800 and hashlib.sha256(image).hexdigest() == PIN, 'image identity')
    code = image[0x12a08-0x8000:0x12a14-0x8000]
    require(hashlib.sha256(code).hexdigest() == SPAN, 'entry identity')
    rows = decode(code)
    require(rows == EXPECTED, 'instruction mismatch')
    for fake in (code[:-1], b'\0\0' + code[2:], code[:8] + b'\x13\0\0\0'):
        try: decode(fake)
        except ValueError: continue
        raise ValueError('forgery not rejected')
    changed = bytearray(code); changed[2] ^= 4
    require(decode(changed) != EXPECTED, 'valid altered instruction not detected')
    rng = random.Random(0x12a08)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        libs = [compile_dll(tmp, False), compile_dll(tmp, True)]
        for case in range(1000):
            sp = [0, 4, 0xfffffff0, 0x20000100][case % 4] if case < 40 else rng.getrandbits(32)
            initial = (sp, rng.getrandbits(32), rng.getrandbits(32), rng.getrandbits(32))
            # Same sparse map for all addresses, including overlapping or wraparound aliases.
            seed = {(sp - 8 + j) & MASK: rng.randrange(256) for j in range(12)}
            expected_mem = seed.copy()
            expected, trace = oracle(rows, initial, expected_mem)
            for lib in libs:
                mem, events = seed.copy(), []
                @CALLBACK
                def store(_ctx, addr, width, value):
                    events.append((addr, width, value))
                    for j in range(width): mem[(addr+j) & MASK] = (value >> (8*j)) & 255
                state = State(*initial, 0x12a08)
                lib.entry(C.byref(state), store, None)
                actual = tuple(getattr(state, x) for x in ('sp', 's0', 'ra', 'a0', 'pc'))
                require((actual, events, mem) == (expected, trace, expected_mem), f'differential case {case}')
        kernel = C.WinDLL('kernel32', use_last_error=True)
        kernel.FreeLibrary.argtypes = [C.c_void_p]
        kernel.FreeLibrary.restype = C.c_int
        for lib in libs:
            require(kernel.FreeLibrary(lib._handle) != 0, 'FreeLibrary failed')
    print('PASS: pinned 12 bytes, five decoded instructions, negative tests, 1000 C11/C++17 differential cases')


if __name__ == '__main__': run()
