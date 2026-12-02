#!/usr/bin/env python3
"""Finite decoder and differential tests; no Python assert, including under -O."""
import ctypes as C
import hashlib
from pathlib import Path
import random
import subprocess
import tempfile
import test as entry
import test_81aa as getter

require = entry.require
MASK = entry.MASK
HERE = Path(__file__).resolve().parent
START = 0x12a14
EXPECTED = [(0x12a14, 'bnez', 10, 0x12a20), (0x12a16, 'lhu', 14, 8, 0),
            (0x12a1a, 'li', 15, 1), (0x12a1c, 'bne', 14, 15, 0x12a5e),
            (0x12a20, 'li', 10, 0), (0x12a22, 'jal', 1, 0x821e, 0x12a26)]


def decode(code):
    rows, i = [], 0
    while i < len(code):
        require(i + 2 <= len(code), 'truncated halfword')
        pc = START + i
        h = int.from_bytes(code[i:i+2], 'little')
        if h & 3 == 3:
            require(i + 4 <= len(code), 'truncated word')
            w = int.from_bytes(code[i:i+4], 'little')
            op, f = w & 127, (w >> 12) & 7
            rd, rs1, rs2 = (w >> 7) & 31, (w >> 15) & 31, (w >> 20) & 31
            if op == 3 and f == 5:
                rows.append((pc, 'lhu', rd, rs1, entry.sx(w >> 20, 12)))
            elif op == 0x63 and f == 1:
                imm = ((w >> 31) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 63) << 5) | (((w >> 8) & 15) << 1)
                rows.append((pc, 'bne', rs1, rs2, (pc + entry.sx(imm, 13)) & MASK))
            elif op == 0x6f:
                imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
                rows.append((pc, 'jal', rd, (pc + entry.sx(imm, 21)) & MASK, pc + 4))
            else: raise ValueError('unsupported word')
            i += 4
        else:
            q, f = h & 3, h >> 13
            if q == 1 and f == 7:
                imm = (((h >> 12) & 1) << 8) | (((h >> 10) & 3) << 3) | (((h >> 5) & 3) << 6) | (((h >> 3) & 3) << 1) | (((h >> 2) & 1) << 5)
                rows.append((pc, 'bnez', 8 + ((h >> 7) & 7), (pc + entry.sx(imm, 9)) & MASK))
            elif q == 1 and f == 2 and (h >> 7) & 31:
                rows.append((pc, 'li', (h >> 7) & 31, entry.sx(((h >> 12) & 1) << 5 | ((h >> 2) & 31), 6)))
            else: raise ValueError('unsupported compressed')
            i += 2
    return rows


class State(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in ('sp', 's0', 'ra', 'gp', 'a0', 'a4', 'a5', 'pc')]
READ = C.CFUNCTYPE(C.c_uint16, C.c_void_p, C.c_uint32)


def oracle(rows, state, mem):
    r = [0] * 32
    r[2], r[8], r[1], r[3], r[10], r[14], r[15], pc = state
    table = {row[0]: row for row in rows}
    events = []
    while pc in table:
        row = table[pc]; op = row[1]
        if op == 'bnez': pc = row[3] if r[row[2]] else pc + 2
        elif op == 'lhu':
            addr = (r[row[3]] + row[4]) & MASK
            value = mem.get(addr, 0) | (mem.get((addr + 1) & MASK, 0) << 8)
            events.append(('read16', addr, value)); r[row[2]] = value; pc += 4
        elif op == 'li': r[row[2]] = row[3] & MASK; pc += 2
        elif op == 'bne': pc = row[4] if r[row[2]] != r[row[3]] else pc + 4
        elif op == 'jal': r[row[2]] = row[4]; pc = row[3]; break
        else: raise ValueError('bad instruction')
    return (r[2], r[8], r[1], r[3], r[10], r[14], r[15], pc), events


def build(tmp, cpp):
    vc = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
    dll = Path(tmp) / ('next_cpp.dll' if cpp else 'next_c.dll')
    batch = Path(tmp) / ('next_cpp.cmd' if cpp else 'next_c.cmd')
    flags = '/TP /std:c++17' if cpp else '/TC /std:c11'
    batch.write_text(f'@echo off\ncall "{vc}" >nul && cl /nologo /W4 /WX /LD {flags} "{HERE / "next_12a14.c"}" /link /OUT:"{dll}"\n')
    subprocess.run(['cmd.exe', '/d', '/c', str(batch)], cwd=tmp, check=True)
    lib = C.CDLL(str(dll)); lib.next_12a14.argtypes = [C.POINTER(State), READ, C.c_void_p]; lib.next_12a14.restype = None
    return lib


def run():
    image = entry.BIN.read_bytes()
    require(len(image) == 76800 and hashlib.sha256(image).hexdigest() == entry.PIN, 'image pin')
    code = image[START-0x8000:0x12a26-0x8000]
    rows = decode(code)
    require(code.hex() == '11e50357040085476311f7040145ef50cfff' and rows == EXPECTED, 'instruction pin')
    for bad in (code[:-1], b'\0\0' + code[2:], code[:2] + b'\x13\0\0\0' + code[6:]):
        try: decode(bad)
        except ValueError: continue
        raise ValueError('invalid encoding accepted')
    for pos in (0, 2, 6, 8, 12, 14):
        altered = bytearray(code); altered[pos] ^= 4
        try: result = decode(altered)
        except ValueError: continue
        require(result != rows, 'valid mutation undetected')
    require(hashlib.sha256(image[0xaa08:0xaa14]).hexdigest() == entry.SPAN and entry.decode(image[0xaa08:0xaa14]) == entry.EXPECTED, 'entry pin')
    require(getter.decode(image[0x1aa:0x1b0]) == [('lbu', 10, 3, 167), ('jr', 1)], 'getter pin')
    rng = random.Random(0x12a14)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        libs = [(entry.compile_dll(tmp, cpp), getter.build(tmp, cpp), build(tmp, cpp)) for cpp in (False, True)]
        seen = set()
        for case in range(1200):
            sp = [0, 1, 4, 8, 0xffffffff, 0x20000100][case % 6] if case < 120 else rng.getrandbits(32)
            record = (sp - 8 + case % 10) & MASK if case % 3 == 0 else (0xffffffff if case % 11 == 0 else rng.getrandbits(32))
            gpaddr = record if case % 4 == 0 else ((sp - 8 + case % 8) & MASK if case % 4 == 1 else rng.getrandbits(32))
            gp = (gpaddr - 167) & MASK
            initial = (sp, rng.getrandbits(32), rng.getrandbits(32), record)
            seed = {record: case % 3, (record + 1) & MASK: 0, gpaddr: 0 if case % 2 else 1}
            a4, a5 = rng.getrandbits(32), rng.getrandbits(32)
            mem = seed.copy(); ee, stores = entry.oracle(entry.EXPECTED, initial, mem)
            byte = mem.get(gpaddr, 0)
            before = (ee[0], ee[1], ee[2], gp, byte, a4, a5, 0x12a14)
            expected, reads = oracle(rows, before, mem)
            seen.add(('call' if expected[-1] == 0x821e else 'reject', bool(byte)))
            for elib, glib, nlib in libs:
                actualmem = seed.copy(); events = []
                @entry.CALLBACK
                def store(_ctx, addr, width, value):
                    events.append(('store', addr, width, value))
                    for j in range(width): actualmem[(addr+j) & MASK] = (value >> (8*j)) & 255
                @getter.LOAD
                def load(_ctx, addr):
                    value = actualmem.get(addr, 0); events.append(('load', addr, 1, value)); return value
                @READ
                def read16(_ctx, addr):
                    value = actualmem.get(addr, 0) | actualmem.get((addr+1) & MASK, 0) << 8
                    events.append(('read16', addr, value)); return value
                es = entry.State(*initial, 0x12a08); elib.entry(C.byref(es), store, None)
                require(es.pc == 0x81aa and es.ra == 0x12a14, f'entry call boundary case {case}')
                gs = getter.State(gp, es.ra, es.a0, es.pc); glib.getter_81aa(C.byref(gs), load, None)
                require(gs.pc == 0x12a14, f'getter return boundary case {case}')
                ns = State(es.sp, es.s0, gs.ra, gs.gp, gs.a0, a4, a5, gs.pc)
                nlib.next_12a14(C.byref(ns), read16, None)
                got = tuple(getattr(ns, n) for n, _ in State._fields_)
                wanted_events = [('store', *x) for x in stores] + [('load', gpaddr, 1, byte)] + reads
                require((got, events, actualmem) == (expected, wanted_events, mem), f'case {case}')
        require(seen == {('call', True), ('call', False), ('reject', False)}, f'branch coverage {seen}')
        # Direct states include arbitrary non-byte a0, wrapped halfword, and all outcomes.
        for _, _, nlib in libs:
            for a0, address, value in [(0, 0xffffffff, 1), (0, 0xffffffff, 0xffff), (0xffffffff, 7, 1)]:
                mem = {address: value & 255, (address + 1) & MASK: value >> 8}
                before = (0xffffffff, address, 0x12345678, 0xffffffff, a0, 0xdeadbeef, 0x87654321, START)
                expected, reads = oracle(rows, before, mem); events = []
                @READ
                def read16(_ctx, addr):
                    v = mem.get(addr, 0) | (mem.get((addr + 1) & MASK, 0) << 8)
                    events.append(('read16', addr, v)); return v
                state = State(*before); nlib.next_12a14(C.byref(state), read16, None)
                require((tuple(getattr(state, n) for n, _ in State._fields_), events) == (expected, reads), 'direct case')
        kernel = C.WinDLL('kernel32', use_last_error=True); kernel.FreeLibrary.argtypes = [C.c_void_p]; kernel.FreeLibrary.restype = C.c_int
        for group in libs:
            for lib in group: require(kernel.FreeLibrary(lib._handle) != 0, 'FreeLibrary')
    print('PASS: BIN pin, finite decoder, mutations, 1200 shared-memory C11/C++17 cases')


if __name__ == '__main__': run()
