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
BASE, START, END = 0x8000, 0x9250, 0x9290
MASK = 0xffffffff
CALLS = 14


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
        pc = START + i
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
                op = ('addi', rd, rd, sx((((w >> 12) & 1) << 5) | ((w >> 2) & 31), 6))
            elif q == 2 and f == 6:
                op = ('sw', (w >> 2) & 31, 2, (((w >> 9) & 15) << 2) | (((w >> 7) & 3) << 6))
            elif q == 2 and f == 2 and rd:
                op = ('lw', rd, 2, (((w >> 12) & 1) << 5) | (((w >> 4) & 7) << 2) | (((w >> 2) & 3) << 6))
            elif q == 1 and f == 1:  # RV32 C.JAL
                imm = (((w >> 12) & 1) << 11) | (((w >> 11) & 1) << 4) | (((w >> 9) & 3) << 8) | (((w >> 8) & 1) << 10) | (((w >> 7) & 1) << 6) | (((w >> 6) & 1) << 7) | (((w >> 3) & 7) << 1) | (((w >> 2) & 1) << 5)
                op = ('jal', 1, (pc + sx(imm, 12)) & MASK, pc + 2)
            else:
                raise ValueError('unsupported compressed opcode')
        out.append((pc, op))
        i += n
    return out


def oracle(rows, registers, memory):
    r, events, pc = registers.copy(), [], rows[0][0]
    for at, op in rows:
        kind = op[0]
        pc = at + 2  # every non-jal row here is a 16-bit instruction
        if kind == 'addi': r[op[1]] = (r[op[2]] + op[3]) & MASK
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
    batch.write_text(f'@echo off\ncall "{vc}" >nul\n"{compiler}" /nologo /W4 /WX /O2 /LD {flags} "{HERE / "init_sequence.c"}" /link /OUT:"{dll}"\n', encoding='utf-8')
    subprocess.run(['cmd.exe', '/d', '/c', str(batch)], cwd=tmp, check=True, capture_output=True)
    lib = C.CDLL(str(dll))
    lib.init_prologue.argtypes = [C.POINTER(State), STORE, C.c_void_p]
    lib.init_call.argtypes = [C.POINTER(State), C.c_uint32]
    lib.init_epilogue.argtypes = [C.POINTER(State), LOAD, C.c_void_p]
    lib.init_call_count.restype = C.c_uint32
    lib.init_call_pc.argtypes = [C.c_uint32]
    lib.init_call_pc.restype = C.c_uint32
    for fn in (lib.init_prologue, lib.init_call, lib.init_epilogue): fn.restype = None
    return lib


def verify_case(lib, stage, rows, registers, seed):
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
    if stage == 'prologue': lib.init_prologue(C.byref(s), store, None)
    elif stage == 'epilogue': lib.init_epilogue(C.byref(s), load, None)
    else: lib.init_call(C.byref(s), stage)
    require((list(s.r), s.pc, events, memory) == expected, f'stage {stage}: differential mismatch')


def run():
    image = BIN.read_bytes()
    require(len(image) == 76800 and hashlib.sha256(image).hexdigest() == PIN, 'image identity')
    code = image[START - BASE:END - BASE]
    span = hashlib.sha256(code).hexdigest()
    rows = decode(code)
    require([r[1][0] for r in rows] == ['addi', 'sw'] + ['jal'] * CALLS + ['lw', 'addi', 'jal'], 'instruction shape')
    require(rows[0][1][3] == -16 and rows[-2][1][3] == 16, 'frame size')
    require(all(rows[2 + k][1][1] == 1 and rows[2 + k][1][3] == rows[3 + k][0] for k in range(CALLS)), 'call return points contiguous')
    require(rows[-1][1][1] == 0 and rows[-1][0] + 4 == END, 'tail jump discards link')
    stages = {'prologue': rows[:2]}
    stages.update({k: rows[2 + k:3 + k] for k in range(CALLS)})
    stages['epilogue'] = rows[2 + CALLS:]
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
    rng = random.Random(0x9250)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        libs = [compile_dll(tmp, False), compile_dll(tmp, True)]
        for lib in libs:
            require(lib.init_call_count() == CALLS, 'call count')
            require([lib.init_call_pc(k) for k in range(CALLS)] == [rows[2 + k][0] for k in range(CALLS)], 'call pcs')
        for case in range(2000):
            r = [rng.getrandbits(32) for _ in range(32)]; r[0] = 0
            if case < 64: r[2] = [0, 1, 4, 12, 16, MASK-15, MASK-11, MASK][case % 8]
            seed = {(r[2] + o + j) & MASK: rng.randrange(256) for o in (12, 28) for j in range(4)}
            for lib in libs:
                for stage, srows in stages.items(): verify_case(lib, stage, srows, r, seed)
        kernel = C.WinDLL('kernel32', use_last_error=True)
        kernel.FreeLibrary.argtypes = [C.c_void_p]; kernel.FreeLibrary.restype = C.c_int
        for lib in libs: require(kernel.FreeLibrary(lib._handle), 'FreeLibrary')
    print(json.dumps(dict(image_sha256=PIN, span_sha256=span, span_bytes=len(code), instructions=len(rows),
                          boundaries=len(stages), cases_per_boundary_per_language=2000, languages=['C11', 'C++17'],
                          differential_comparisons=2000 * 2 * len(stages), single_bit_mutations_rejected=rejected,
                          truncations_rejected=len(code), call_targets=[hex(rows[2 + k][1][2]) for k in range(CALLS)],
                          tail_target=hex(rows[-1][1][2]), hardware_validated=False), indent=2))


if __name__ == '__main__': run()
