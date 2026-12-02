"""Offline differential verification of 0x17002 against a finite decoder of the original bytes."""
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
BASE, START, END = 0x8000, 0x17002, 0x17040
CALLEE = 0x16b0a
SENTINEL = 0x7fff0000
MASK = 0xffffffff
BLOCKS = [0x17002, 0x17010, 0x1701c, 0x17020, 0x1702a, 0x17036, 0x1703a]

# Cross-checked once against radare2 disassembly of the same 62 bytes.
EXPECTED = [
    (0x17002, ('addi', 2, 2, -16)), (0x17004, ('lbu', 15, 3, 360)), (0x17008, ('sw', 1, 2, 12)),
    (0x1700a, ('andi', 14, 15, 1)), (0x1700e, ('beq', 14, 0, 0x17020)),
    (0x17010, ('andi', 15, 15, -2)), (0x17012, ('addi', 10, 0, 1)), (0x17014, ('sb', 15, 3, 360)),
    (0x17018, ('jal', 1, CALLEE, 0x1701c)), (0x1701c, ('sb', 0, 3, 361)),
    (0x17020, ('lbu', 15, 3, 360)), (0x17024, ('andi', 14, 15, 2)), (0x17028, ('beq', 14, 0, 0x1703a)),
    (0x1702a, ('andi', 15, 15, -3)), (0x1702c, ('addi', 10, 0, 2)), (0x1702e, ('sb', 15, 3, 360)),
    (0x17032, ('jal', 1, CALLEE, 0x17036)), (0x17036, ('sb', 0, 3, 362)),
    (0x1703a, ('lw', 1, 2, 12)), (0x1703c, ('addi', 2, 2, 16)), (0x1703e, ('jr', 1)),
]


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
            opc, rd, f3, rs1, rs2 = w & 127, (w >> 7) & 31, (w >> 12) & 7, (w >> 15) & 31, (w >> 20) & 31
            if opc == 0x6f:
                imm = ((w >> 31) << 20) | (((w >> 21) & 1023) << 1) | (((w >> 20) & 1) << 11) | (((w >> 12) & 255) << 12)
                op = ('jal', rd, (pc + sx(imm, 21)) & MASK, pc + 4)
            elif opc == 0x13 and f3 == 7:
                op = ('andi', rd, rs1, sx(w >> 20, 12))
            elif opc == 0x03 and f3 == 4:
                op = ('lbu', rd, rs1, sx(w >> 20, 12))
            elif opc == 0x23 and f3 == 0:
                op = ('sb', rs2, rs1, sx(((w >> 25) << 5) | rd, 12))
            else:
                raise ValueError('unsupported wide opcode')
            n = 4
        else:
            q, f, rd = w & 3, w >> 13, (w >> 7) & 31
            n = 2
            imm6 = sx((((w >> 12) & 1) << 5) | ((w >> 2) & 31), 6)
            if q == 1 and f == 0 and rd:
                op = ('addi', rd, rd, imm6)
            elif q == 1 and f == 2 and rd:
                op = ('addi', rd, 0, imm6)
            elif q == 1 and f == 4 and (w >> 10) & 3 == 2:
                op = ('andi', 8 + ((w >> 7) & 7), 8 + ((w >> 7) & 7), imm6)
            elif q == 1 and f == 6:
                imm = sx((((w >> 12) & 1) << 8) | (((w >> 10) & 3) << 3) | (((w >> 5) & 3) << 6) | (((w >> 3) & 3) << 1) | (((w >> 2) & 1) << 5), 9)
                op = ('beq', 8 + ((w >> 7) & 7), 0, (pc + imm) & MASK)
            elif q == 2 and f == 6:
                op = ('sw', (w >> 2) & 31, 2, (((w >> 9) & 15) << 2) | (((w >> 7) & 3) << 6))
            elif q == 2 and f == 2 and rd:
                op = ('lw', rd, 2, (((w >> 12) & 1) << 5) | (((w >> 4) & 7) << 2) | (((w >> 2) & 3) << 6))
            elif q == 2 and f == 4 and not (w & 0x1000) and rd and not ((w >> 2) & 31):
                op = ('jr', rd)
            else:
                raise ValueError('unsupported compressed opcode')
        out.append((pc, op))
        i += n
    return out


class Machine:
    def __init__(self, regs, memory):
        self.r, self.m, self.trace = list(regs), dict(memory), []

    def load(self, addr, size):
        value = sum(self.m.get((addr + j) & MASK, 0) << (8 * j) for j in range(size))
        self.trace.append(('ld', addr, size, value))
        return value

    def store(self, addr, size, value):
        self.trace.append(('st', addr, size, value & ((1 << (8 * size)) - 1)))
        for j in range(size): self.m[(addr + j) & MASK] = (value >> (8 * j)) & 255


def oracle_run(rows, regs, memory, effect):
    prog = {pc: (op, rows[i + 1][0] if i + 1 < len(rows) else END) for i, (pc, op) in enumerate(rows)}
    mc, pc, calls = Machine(regs, memory), START, 0
    for _ in range(100):
        if pc == SENTINEL: break
        if pc == CALLEE:
            effect(mc, calls); calls += 1; mc.trace.append(('call', mc.r[:]))
            pc = mc.ret_to; continue
        op, nxt = prog[pc]
        k, r = op[0], mc.r
        pc = nxt
        if k == 'addi': r[op[1]] = (r[op[2]] + op[3]) & MASK
        elif k == 'andi': r[op[1]] = r[op[2]] & (op[3] & MASK)
        elif k == 'lbu': r[op[1]] = mc.load((r[op[2]] + op[3]) & MASK, 1)
        elif k == 'lw': r[op[1]] = mc.load((r[op[2]] + op[3]) & MASK, 4)
        elif k == 'sb': mc.store((r[op[2]] + op[3]) & MASK, 1, r[op[1]])
        elif k == 'sw': mc.store((r[op[2]] + op[3]) & MASK, 4, r[op[1]])
        elif k == 'beq':
            if r[op[1]] == r[op[2]]: pc = op[3]
        elif k == 'jal':
            if op[1]: r[op[1]] = op[3]
            pc = op[2]
            if pc == CALLEE: mc.ret_to = op[3]
        elif k == 'jr': pc = r[op[1]] & ~1 & MASK
        else: raise ValueError('oracle opcode')
        r[0] = 0
    else:
        raise ValueError('oracle did not finish')
    return mc


class State(C.Structure):
    _fields_ = [('r', C.c_uint32 * 32), ('pc', C.c_uint32)]


LOAD = C.CFUNCTYPE(C.c_uint32, C.c_void_p, C.c_uint32, C.c_uint32)
STORE = C.CFUNCTYPE(None, C.c_void_p, C.c_uint32, C.c_uint32, C.c_uint32)


def compile_dll(tmp, cpp):
    vc = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
    compiler = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\cl.exe'
    name = 'cpp' if cpp else 'c'
    dll = Path(tmp) / (name + '.dll')
    batch = Path(tmp) / (name + '.cmd')
    flags = '/TP /std:c++17' if cpp else '/TC /std:c11'
    batch.write_text(f'@echo off\ncall "{vc}" >nul\n"{compiler}" /nologo /W4 /WX /O2 /LD {flags} "{HERE / "func_17002.c"}" /link /OUT:"{dll}"\n', encoding='utf-8')
    subprocess.run(['cmd.exe', '/d', '/c', str(batch)], cwd=tmp, check=True, capture_output=True)
    lib = C.CDLL(str(dll))
    fns = {}
    for pc in BLOCKS:
        fn = getattr(lib, f'blk_{pc:x}')
        fn.argtypes = [C.POINTER(State), LOAD, STORE, C.c_void_p]; fn.restype = None
        fns[pc] = fn
    return lib, fns


def model_run(fns, regs, memory, effect):
    mc, calls = Machine(regs, memory), 0
    s = State((C.c_uint32 * 32)(*regs), START)
    @LOAD
    def load(_, addr, size): return mc.load(addr, size)
    @STORE
    def store(_, addr, size, value): mc.store(addr, size, value)
    for _ in range(100):
        if s.pc == SENTINEL: break
        if s.pc == CALLEE:
            mc.r = list(s.r); effect(mc, calls); calls += 1; mc.trace.append(('call', mc.r[:]))
            s.r[:] = mc.r; s.pc = mc.ret_to; continue
        require(s.pc in fns, f'model left block map at {s.pc:#x}')
        was = s.pc
        fns[was](C.byref(s), load, store, None)
        s.r[0] = 0
        if s.pc == CALLEE: mc.ret_to = s.r[1]
    else:
        raise ValueError('model did not finish')
    mc.r = list(s.r)
    return mc


def make_effect(seed, gp):
    def effect(mc, index):
        rng = random.Random(seed * 131 + index)
        ret = mc.ret_to
        for i in range(1, 32): mc.r[i] = rng.getrandbits(32)
        for _ in range(rng.randrange(3)):
            mc.store((gp + 360 + rng.randrange(4)) & MASK, 1, rng.getrandbits(8))
        mc.ret_to = ret
    return effect


def run():
    image = BIN.read_bytes()
    require(len(image) == 76800 and hashlib.sha256(image).hexdigest() == PIN, 'image identity')
    code = image[START - BASE:END - BASE]
    span = hashlib.sha256(code).hexdigest()
    rows = decode(code)
    require(rows == EXPECTED, 'decoded instructions')
    starts = {pc for pc, _ in rows}
    require(all(b in starts for b in BLOCKS), 'block starts are instruction boundaries')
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
    rng = random.Random(0x17002)
    paths = set()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        libs = [compile_dll(tmp, False), compile_dll(tmp, True)]
        for case in range(3000):
            regs = [rng.getrandbits(32) for _ in range(32)]; regs[0] = 0; regs[1] = SENTINEL
            if case < 64: regs[2] = [0, 1, 4, 12, 16, MASK-15, MASK-11, MASK][case % 8]
            if case % 5 == 0: regs[3] = rng.choice([0, MASK - 100, 0x20002e98])
            gp, sp = regs[3], regs[2]
            memory = {}
            for base, n in ((gp + 360, 4), (sp + 12, 4), (sp - 4, 20)):
                for j in range(n): memory[(base + j) & MASK] = rng.randrange(256)
            if case % 3 == 0: memory[(gp + 360) & MASK] = rng.choice([0, 1, 2, 3, 0xff, 0xfc])
            memory[(sp + 12) & MASK] = rng.randrange(256) & ~1 if case % 4 else memory[(sp + 12) & MASK]
            # Return address saved by the prologue is overwritten at sp+12 before the epilogue reload,
            # so the sentinel only controls the path where nothing overwrites it.
            effect = make_effect(case, gp)
            expected = oracle_run(rows, regs, memory, effect)
            paths.add(tuple(e[0] for e in expected.trace if e[0] == 'call') + (sum(e[0] == 'call' for e in expected.trace),))
            for _, fns in libs:
                actual = model_run(fns, regs, memory, effect)
                require(actual.trace == expected.trace and actual.r == expected.r and actual.m == expected.m,
                        f'case {case}: differential mismatch')
        kernel = C.WinDLL('kernel32', use_last_error=True)
        kernel.FreeLibrary.argtypes = [C.c_void_p]; kernel.FreeLibrary.restype = C.c_int
        for lib, _ in libs: require(kernel.FreeLibrary(lib._handle), 'FreeLibrary')
    print(json.dumps(dict(image_sha256=PIN, span_sha256=span, span_bytes=len(code), instructions=len(rows),
                          blocks=len(BLOCKS), cases_per_language=3000, languages=['C11', 'C++17'],
                          single_bit_mutations_rejected=rejected, truncations_rejected=len(code),
                          call_count_paths_seen=sorted({p[-1] for p in paths}), hardware_validated=False), indent=2))


if __name__ == '__main__': run()
