#!/usr/bin/env python3
"""Pinned RV32 getter and entry composition; all checks survive python -O."""
import ctypes as C
import hashlib
from pathlib import Path
import random
import subprocess
import tempfile
import test as entry

HERE = Path(__file__).resolve().parent
MASK = 0xffffffff


def decode(code):
    entry.require(len(code) == 6, 'getter span length')
    w = int.from_bytes(code[:4], 'little')
    entry.require(w & 127 == 3 and (w >> 12) & 7 == 4, 'expected LBU')
    rd, rs = (w >> 7) & 31, (w >> 15) & 31
    imm = entry.sx(w >> 20, 12)
    h = int.from_bytes(code[4:], 'little')
    entry.require(h & 0xf07f == 0x8002 and (h >> 7) & 31, 'expected C.JR')
    return [('lbu', rd, rs, imm), ('jr', (h >> 7) & 31)]


class State(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in ('gp', 'ra', 'a0', 'pc')]

LOAD = C.CFUNCTYPE(C.c_uint8, C.c_void_p, C.c_uint32)


def build(tmp, cpp):
    vc = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
    dll = Path(tmp) / ('getter_cpp.dll' if cpp else 'getter_c.dll')
    batch = Path(tmp) / ('getter_cpp.cmd' if cpp else 'getter_c.cmd')
    flags = '/TP /std:c++17' if cpp else '/TC /std:c11'
    batch.write_text(f'@echo off\ncall "{vc}" >nul && cl /nologo /W4 /WX /LD {flags} "{HERE / "getter_81aa.c"}" /link /OUT:"{dll}"\n', encoding='utf-8')
    subprocess.run(['cmd.exe', '/d', '/c', str(batch)], cwd=tmp, check=True)
    lib = C.CDLL(str(dll))
    lib.getter_81aa.argtypes = [C.POINTER(State), LOAD, C.c_void_p]
    lib.getter_81aa.restype = None
    return lib


def run():
    image = entry.BIN.read_bytes()
    entry.require(len(image) == 76800 and hashlib.sha256(image).hexdigest() == entry.PIN, 'image identity')
    code = image[0x1aa:0x1b0]
    rows = decode(code)
    entry.require(code.hex() == '03c5710a8280' and rows == [('lbu', 10, 3, 167), ('jr', 1)], 'getter instruction identity')
    ec = image[0xaa08:0xaa14]
    entry.require(hashlib.sha256(ec).hexdigest() == entry.SPAN and entry.decode(ec) == entry.EXPECTED, 'entry identity')
    for fake in (code[:-1], b'\0' + code[1:], code[:4] + b'\x02\x80'):
        try:
            decode(fake)
        except ValueError:
            continue
        raise ValueError('invalid getter accepted')
    altered = bytearray(code); altered[2] ^= 0x10
    entry.require(decode(altered) != rows, 'changed legal instruction undetected')
    rng = random.Random(0x81aa)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        pairs = [(entry.compile_dll(tmp, cpp), build(tmp, cpp)) for cpp in (False, True)]
        counterexamples = set()
        for case in range(1200):
            sp = [0, 1, 4, 8, 0xffffffff, 0x20000100][case % 6] if case < 120 else rng.getrandbits(32)
            initial = (sp, rng.getrandbits(32), rng.getrandbits(32), rng.getrandbits(32))
            # Exercise each byte of both saved words, plus non-alias and wraparound.
            address = ((sp - 8 + case % 8) & MASK) if case % 3 != 2 else rng.getrandbits(32)
            gp = (address - 167) & MASK
            seed = {address: rng.randrange(256)}
            expected_mem = seed.copy()
            expected_entry, expected_events = entry.oracle(entry.EXPECTED, initial, expected_mem)
            # Interpret the decoded load and C.JR using RV32 register state.
            r = [0] * 32
            r[2], r[8], r[1], r[10], _ = expected_entry
            r[3] = gp
            op, rd, base, offset = rows[0]
            entry.require(op == 'lbu', 'oracle opcode')
            load_addr = (r[base] + offset) & MASK
            r[rd] = expected_mem.get(load_addr, 0)
            expected_pc = r[rows[1][1]] & ~1
            for elib, glib in pairs:
                mem, events = seed.copy(), []
                @entry.CALLBACK
                def store(_ctx, addr, width, value):
                    events.append(('store', addr, width, value))
                    for j in range(width): mem[(addr + j) & MASK] = (value >> (8*j)) & 255
                @LOAD
                def load(_ctx, addr):
                    value = mem.get(addr, 0)
                    events.append(('load', addr, 1, value))
                    return value
                es = entry.State(*initial, 0x12a08)
                elib.entry(C.byref(es), store, None)
                gs = State(gp, es.ra, es.a0, es.pc)
                glib.getter_81aa(C.byref(gs), load, None)
                actual_entry = (es.sp, es.s0, es.ra, es.a0, es.pc)
                want_events = [('store', *e) for e in expected_events] + [('load', load_addr, 1, r[10])]
                entry.require((actual_entry, gs.gp, gs.ra, gs.a0, gs.pc, events, mem) ==
                              (expected_entry, gp, r[1], r[10], expected_pc, want_events, expected_mem), f'composition case {case}')
                if case % 3 != 2 and seed[address] != r[10]:
                    entry.require(gs.a0 != seed[address], 'store/load alias counterexample')
                    counterexamples.add(case % 8 // 4)
        entry.require(counterexamples == {0, 1}, 'missing s0/ra alias counterexamples')
        # Direct getter tests include odd return addresses and address wrapping.
        for _, lib in pairs:
            for gp, ra, byte in [(0xffffffff, 0xffffffff, 255), (0xffffff59, 3, 128), (0, 0, 0)]:
                addresses = []
                @LOAD
                def load(_ctx, addr):
                    addresses.append(addr)
                    return byte
                s = State(gp, ra, 0xffffffff, 0x81aa)
                lib.getter_81aa(C.byref(s), load, None)
                entry.require(addresses == [(gp + 167) & MASK], 'direct address')
                entry.require((s.gp, s.ra, s.a0, s.pc) == (gp, ra, byte, ra & ~1), 'direct getter')
        kernel = C.WinDLL('kernel32', use_last_error=True)
        kernel.FreeLibrary.argtypes = [C.c_void_p]
        kernel.FreeLibrary.restype = C.c_int
        for pair in pairs:
            for lib in pair:
                entry.require(kernel.FreeLibrary(lib._handle) != 0, 'FreeLibrary failed')
    print('PASS: pinned getter, decoding, negative cases, 1200 shared-memory C11/C++17 compositions and direct boundaries')


if __name__ == '__main__':
    run()
