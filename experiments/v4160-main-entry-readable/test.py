"""Offline differential verification against a finite decoder of original bytes."""
import ctypes as C
import hashlib
import json
from pathlib import Path
import random
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
SPAN = '87dd87b4471d5281a6185185b66e454ac79136553f837e3c9a3c2abdfb85ead5'
MASK = 0xffffffff


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sx(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v


def decode(data):
    out, i = [], 0
    while i < len(data):
        require(i + 2 <= len(data), 'truncated halfword')
        w = int.from_bytes(data[i:i+2], 'little')
        pc = 0x9008 + i
        if w & 3 == 3:
            require(i + 4 <= len(data), 'truncated word')
            w = int.from_bytes(data[i:i+4], 'little')
            require(w & 127 == 0x6f, 'unsupported wide opcode')
            imm = ((w >> 31) << 20) | (((w >> 21) & 1023) << 1) | (((w >> 20) & 1) << 11) | (((w >> 12) & 255) << 12)
            op = ('jal', (w >> 7) & 31, (pc + sx(imm, 21)) & MASK, pc + 4)
            n = 4
        else:
            q, f, rd = w & 3, w >> 13, (w >> 7) & 31
            n = 2
            if q == 1 and f == 0 and rd:
                imm = sx((((w >> 12) & 1) << 5) | ((w >> 2) & 31), 6)
                op = ('addi', rd, rd, imm)
            elif q == 2 and f == 6:
                imm = (((w >> 9) & 15) << 2) | (((w >> 7) & 3) << 6)
                op = ('sw', (w >> 2) & 31, 2, imm)
            elif q == 1 and f == 1:  # RV32 C.JAL
                imm = (((w >> 12) & 1) << 11) | (((w >> 11) & 1) << 4) | (((w >> 9) & 3) << 8) | (((w >> 8) & 1) << 10) | (((w >> 7) & 1) << 6) | (((w >> 6) & 1) << 7) | (((w >> 3) & 7) << 1) | (((w >> 2) & 1) << 5)
                op = ('jal', 1, (pc + sx(imm, 12)) & MASK, pc + 2)
            elif q == 2 and f == 2 and rd:
                imm = (((w >> 12) & 1) << 5) | (((w >> 4) & 7) << 2) | (((w >> 2) & 3) << 6)
                op = ('lw', rd, 2, imm)
            elif q == 1 and f == 2 and rd:
                op = ('li', rd, sx((((w >> 12) & 1) << 5) | ((w >> 2) & 31), 6))
            elif q == 2 and f == 4 and not (w & 0x1000) and rd and not ((w >> 2) & 31):
                op = ('jr', rd)
            else:
                raise ValueError('unsupported compressed opcode')
        out.append((pc, op))
        i += n
    return out


EXPECTED = [
    (0x9008, ('addi', 2, 2, -16)), (0x900a, ('sw', 1, 2, 12)),
    (0x900c, ('jal', 1, 0x9250, 0x900e)),
    (0x900e, ('jal', 1, 0x8180, 0x9012)),
    (0x9012, ('lw', 1, 2, 12)), (0x9014, ('li', 10, 0)),
    (0x9016, ('addi', 2, 2, 16)), (0x9018, ('jr', 1))]


def oracle(rows, registers, memory):
    r, events, pc = registers.copy(), [], None
    for _, op in rows:
        kind = op[0]
        if kind == 'addi': r[op[1]] = (r[op[2]] + op[3]) & MASK
        elif kind == 'li': r[op[1]] = op[2] & MASK
        elif kind in ('sw', 'lw'):
            addr = (r[op[2]] + op[3]) & MASK
            if kind == 'sw':
                value = r[op[1]]
                for j in range(4): memory[(addr+j) & MASK] = (value >> (8*j)) & 255
            else:
                value = sum(memory.get((addr+j) & MASK, 0) << (8*j) for j in range(4))
                r[op[1]] = value
            events.append((kind, addr, value))
        elif kind == 'jal':
            r[op[1]], pc = op[3], op[2]
        elif kind == 'jr': pc = r[op[1]] & ~1
        else: raise ValueError('oracle opcode')
    return r, pc, events, memory


class State(C.Structure):
    _fields_ = [('r', C.c_uint32 * 32), ('pc', C.c_uint32)]


STORE = C.CFUNCTYPE(None, C.c_void_p, C.c_uint32, C.c_uint32)
LOAD = C.CFUNCTYPE(C.c_uint32, C.c_void_p, C.c_uint32)


def compile_dll(tmp, cpp):
    vc = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
    compiler = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\cl.exe'
    name = 'cpp' if cpp else 'c'
    dll = Path(tmp) / (name + '.dll')
    batch = Path(tmp) / (name + '.cmd')
    flags = '/TP /std:c++17' if cpp else '/TC /std:c11'
    batch.write_text(f'@echo off\ncall "{vc}" >nul\n"{compiler}" /nologo /W4 /WX /O2 /LD {flags} "{HERE / "main_entry.c"}" /link /OUT:"{dll}"\n', encoding='utf-8')
    subprocess.run(['cmd.exe', '/d', '/c', str(batch)], cwd=tmp, check=True, capture_output=True)
    lib = C.CDLL(str(dll))
    lib.main_entry.argtypes = [C.POINTER(State), STORE, C.c_void_p]
    lib.main_after_init.argtypes = [C.POINTER(State)]
    lib.main_after_loop.argtypes = [C.POINTER(State), LOAD, C.c_void_p]
    for fn in (lib.main_entry, lib.main_after_init, lib.main_after_loop): fn.restype = None
    return lib


def verify_case(lib, stage, registers, seed):
    rows = (EXPECTED[:3], EXPECTED[3:4], EXPECTED[4:])[stage]
    expected = oracle(rows, registers, seed.copy())
    memory, events = seed.copy(), []
    @STORE
    def store(_, addr, value):
        events.append(('sw', addr, value))
        for j in range(4): memory[(addr+j) & MASK] = (value >> (8*j)) & 255
    @LOAD
    def load(_, addr):
        value = sum(memory.get((addr+j) & MASK, 0) << (8*j) for j in range(4))
        events.append(('lw', addr, value))
        return value
    s = State((C.c_uint32 * 32)(*registers), rows[0][0])
    if stage == 0: lib.main_entry(C.byref(s), store, None)
    elif stage == 1: lib.main_after_init(C.byref(s))
    else: lib.main_after_loop(C.byref(s), load, None)
    actual = list(s.r), s.pc, events, memory
    require(actual == expected, f'stage {stage}: differential mismatch')


def run():
    image = BIN.read_bytes()
    require(len(image) == 76800 and hashlib.sha256(image).hexdigest() == PIN, 'image identity')
    code = image[0x1008:0x101a]
    require(hashlib.sha256(code).hexdigest() == SPAN, 'span identity')
    require(decode(code) == EXPECTED, 'decoded instructions')
    rejected = 0
    for i in range(len(code) * 8):
        fake = bytearray(code); fake[i//8] ^= 1 << (i % 8)
        try: accepted = decode(fake) == EXPECTED
        except ValueError: accepted = False
        require(not accepted, f'mutation accepted: bit {i}')
        rejected += 1
    for end in range(len(code)):
        try: accepted = decode(code[:end]) == EXPECTED
        except ValueError: accepted = False
        require(not accepted, f'truncation accepted: {end}')
    rng = random.Random(0x9008)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        libs = [compile_dll(tmp, False), compile_dll(tmp, True)]
        for case in range(2000):
            r = [rng.getrandbits(32) for _ in range(32)]; r[0] = 0
            if case < 64: r[2] = [0, 1, 4, 12, 16, MASK-15, MASK-11, MASK][case % 8]
            # Each boundary gets arbitrary post-callee registers/memory, including
            # changed SP and overwritten saved RA; no ABI assumption is injected.
            seed = {(r[2] + 12 + j) & MASK: rng.randrange(256) for j in range(4)}
            for lib in libs:
                for stage in range(3): verify_case(lib, stage, r, seed)
        kernel = C.WinDLL('kernel32', use_last_error=True)
        kernel.FreeLibrary.argtypes = [C.c_void_p]; kernel.FreeLibrary.restype = C.c_int
        for lib in libs: require(kernel.FreeLibrary(lib._handle), 'FreeLibrary')
    result = dict(image_sha256=PIN, span_sha256=SPAN, span_bytes=18, instructions=8,
                  boundaries=3, cases_per_boundary_per_language=2000, languages=['C11', 'C++17'],
                  differential_comparisons=12000, single_bit_mutations_rejected=rejected,
                  truncations_rejected=len(code), hardware_validated=False)
    print(json.dumps(result, indent=2))


if __name__ == '__main__': run()
