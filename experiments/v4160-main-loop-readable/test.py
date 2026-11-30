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
BASE, START, END = 0x8000, 0x8180, 0x81aa
MASK = 0xffffffff
SHAPE = ['addi', 'sw', 'lui', 'sw', 'sw', 'sw', 'lui', 'lui', 'addi',
         'lw', 'jalr', 'jal', 'jal', 'sw', 'jal']


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sx(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v


def cj_imm(w):
    return sx((((w >> 12) & 1) << 11) | (((w >> 11) & 1) << 4) | (((w >> 9) & 3) << 8) | (((w >> 8) & 1) << 10) | (((w >> 7) & 1) << 6) | (((w >> 6) & 1) << 7) | (((w >> 3) & 7) << 1) | (((w >> 2) & 1) << 5), 12)


def decode(data):
    out, i = [], 0
    while i < len(data):
        require(i + 2 <= len(data), 'truncated halfword')
        w = int.from_bytes(data[i:i+2], 'little')
        pc = START + i
        if w & 3 == 3:
            require(i + 4 <= len(data), 'truncated word')
            w = int.from_bytes(data[i:i+4], 'little')
            opc, rd, f3, rs1 = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31
            if opc == 0x6f:
                imm = ((w >> 31) << 20) | (((w >> 21) & 1023) << 1) | (((w >> 20) & 1) << 11) | (((w >> 12) & 255) << 12)
                op = ('jal', rd, (pc + sx(imm, 21)) & MASK, pc + 4)
            elif opc == 0x37:
                op = ('lui', rd, w & 0xfffff000)
            elif opc == 0x13 and f3 == 0:
                op = ('addi', rd, rs1, sx(w >> 20, 12))
            elif opc == 0x03 and f3 == 2:
                op = ('lw', rd, rs1, sx(w >> 20, 12))
            else:
                raise ValueError('unsupported wide opcode')
            n = 4
        else:
            q, f, rd = w & 3, w >> 13, (w >> 7) & 31
            n = 2
            if q == 1 and f == 0 and rd:
                op = ('addi', rd, rd, sx((((w >> 12) & 1) << 5) | ((w >> 2) & 31), 6))
            elif q == 1 and f == 3 and rd not in (0, 2):
                imm = sx((((w >> 12) & 1) << 5) | ((w >> 2) & 31), 6)
                require(imm != 0, 'reserved lui')
                op = ('lui', rd, (imm << 12) & MASK)
            elif q == 2 and f == 6:
                op = ('sw', (w >> 2) & 31, 2, (((w >> 9) & 15) << 2) | (((w >> 7) & 3) << 6))
            elif q == 0 and f == 6:
                op = ('sw', 8 + ((w >> 2) & 7), 8 + ((w >> 7) & 7), (((w >> 10) & 7) << 3) | (((w >> 6) & 1) << 2) | (((w >> 5) & 1) << 6))
            elif q == 2 and f == 4 and (w >> 12) & 1 and rd and not ((w >> 2) & 31):
                op = ('jalr', 1, rd, 0, pc + 2)
            elif q == 1 and f == 5:  # C.J
                op = ('jal', 0, (pc + cj_imm(w)) & MASK, pc + 2)
            else:
                raise ValueError('unsupported compressed opcode')
        out.append((pc, op))
        i += n
    return out


def oracle(rows, end, registers, memory):
    r, events, pc = registers.copy(), [], None
    for _, op in rows:
        kind = op[0]
        if kind == 'addi': r[op[1]] = (r[op[2]] + op[3]) & MASK
        elif kind == 'lui': r[op[1]] = op[2]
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
            if op[1]: r[op[1]] = op[3]
            pc = op[2]
        elif kind == 'jalr':
            target = (r[op[2]] + op[3]) & ~1 & MASK
            r[op[1]] = op[4]
            pc = target
        else: raise ValueError('oracle opcode')
    return r, (end if pc is None else pc), events, memory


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
    batch.write_text(f'@echo off\ncall "{vc}" >nul\n"{compiler}" /nologo /W4 /WX /O2 /LD {flags} "{HERE / "main_loop.c"}" /link /OUT:"{dll}"\n', encoding='utf-8')
    subprocess.run(['cmd.exe', '/d', '/c', str(batch)], cwd=tmp, check=True, capture_output=True)
    lib = C.CDLL(str(dll))
    P = C.POINTER(State)
    lib.loop_prologue.argtypes = [P, STORE, C.c_void_p]
    lib.loop_indirect_call.argtypes = [P, LOAD, C.c_void_p]
    lib.loop_direct_call.argtypes = [P, C.c_uint32]
    lib.loop_tail.argtypes = [P, STORE, C.c_void_p]
    for fn in (lib.loop_prologue, lib.loop_indirect_call, lib.loop_direct_call, lib.loop_tail): fn.restype = None
    return lib


def verify_case(lib, stage, rows, end, registers, seed):
    expected = oracle(rows, end, registers, seed.copy())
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
    p = C.byref(s)
    if stage == 'prologue': lib.loop_prologue(p, store, None)
    elif stage == 'indirect': lib.loop_indirect_call(p, load, None)
    elif stage in ('direct0', 'direct1'): lib.loop_direct_call(p, int(stage[-1]))
    else: lib.loop_tail(p, store, None)
    require((list(s.r), s.pc, events, memory) == expected, f'stage {stage}: differential mismatch')


def run():
    image = BIN.read_bytes()
    require(len(image) == 76800 and hashlib.sha256(image).hexdigest() == PIN, 'image identity')
    code = image[START - BASE:END - BASE]
    span = hashlib.sha256(code).hexdigest()
    rows = decode(code)
    require([r[1][0] for r in rows] == SHAPE, f'instruction shape: {[r[1][0] for r in rows]}')
    stages = {'prologue': rows[:9], 'indirect': rows[9:11], 'direct0': rows[11:12],
              'direct1': rows[12:13], 'tail': rows[13:]}
    require(rows[10][0] + 2 == rows[11][0] and rows[11][1][3] == rows[12][0] and rows[12][1][3] == rows[13][0], 'return points contiguous')
    require(rows[-1][1][1] == 0 and rows[-1][1][2] == rows[9][0] and rows[-1][0] + 2 == END, 'loop back to the indirect call')
    rejected = 0
    for i in range(len(code) * 8):
        fake = bytearray(code); fake[i//8] ^= 1 << (i % 8)
        try: accepted = decode(fake) == rows
        except ValueError: accepted = False
        require(not accepted, f'mutation accepted: bit {i}')
        rejected += 1
    for end in range(len(code)):
        try: accepted = decode(code[:end]) == rows
        except ValueError: accepted = False
        require(not accepted, f'truncation accepted: {end}')
    rng = random.Random(0x8180)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        libs = [compile_dll(tmp, False), compile_dll(tmp, True)]
        for case in range(2000):
            r = [rng.getrandbits(32) for _ in range(32)]; r[0] = 0
            if case < 64: r[2] = [0, 1, 4, 12, 16, MASK-15, MASK-11, MASK][case % 8]
            if case % 7 == 0: r[18] = rng.choice([0, MASK, 0x20000000, 0x1ffffffe])
            seed = {}
            for base in (r[2] - 16, r[2], r[18], r[9]):
                for o in (0, 4, 8, 12):
                    for j in range(4): seed[(base + o + j) & MASK] = rng.randrange(256)
            for lib in libs:
                for stage, srows in stages.items(): verify_case(lib, stage, srows, rows[9][0] if stage == 'prologue' else 0, r, seed)
        kernel = C.WinDLL('kernel32', use_last_error=True)
        kernel.FreeLibrary.argtypes = [C.c_void_p]; kernel.FreeLibrary.restype = C.c_int
        for lib in libs: require(kernel.FreeLibrary(lib._handle), 'FreeLibrary')
    print(json.dumps(dict(image_sha256=PIN, span_sha256=span, span_bytes=len(code), instructions=len(rows),
                          boundaries=len(stages), cases_per_boundary_per_language=2000, languages=['C11', 'C++17'],
                          differential_comparisons=2000 * 2 * len(stages), single_bit_mutations_rejected=rejected,
                          truncations_rejected=len(code), rows=[[hex(p), *map(str, o)] for p, o in rows],
                          hardware_validated=False), indent=2))


if __name__ == '__main__': run()
