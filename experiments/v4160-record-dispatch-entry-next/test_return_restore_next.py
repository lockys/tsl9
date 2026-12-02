#!/usr/bin/env python3
"""Two synthetic external returns, then pinned restore instructions."""
import sys
sys.dont_write_bytecode = True
import ctypes as C
import hashlib
import random
import subprocess
import tempfile
from pathlib import Path
import test_after_821e as first
import test_after_provider_12a50 as second

need = first.need
M = first.M
FIELDS = [n for n, _ in first.State._fields_]
REGS = (2, 8, 1, 10, 11, 12, 15)
HERE = Path(__file__).resolve().parent


def build_restore(tmp, cpp, mutant=False):
    src = (HERE / 'restore_12a5e_next.c').read_text()
    if mutant:
        need(src.count('s->sp + 40u') == 1, 'mutation site')
        src = src.replace('s->sp + 40u', 's->sp + 44u')
    name = ('bad' if mutant else 'restore') + ('cpp' if cpp else 'c')
    path = Path(tmp) / (name + ('.cpp' if cpp else '.c'))
    path.write_text(src)
    dll = Path(tmp) / (name + '.dll')
    bat = Path(tmp) / (name + '.cmd')
    vc = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
    flags = '/TP /std:c++17' if cpp else '/TC /std:c11'
    bat.write_text(f'@echo off\ncall "{vc}" >nul && cl /nologo /W4 /WX /LD {flags} "{path}" /link /OUT:"{dll}"\n')
    subprocess.run(['cmd.exe', '/d', '/c', str(bat)], cwd=tmp, check=True)
    lib = C.CDLL(str(dll))
    lib.restore_12a5e_next.argtypes = [C.POINTER(first.State), first.MEM, C.c_void_p]
    lib.restore_12a5e_next.restype = None
    return lib


def apply(mem, writes):
    for address, width, value in writes:
        first.access(mem, [], address, width, 1, value)


def call_first(lib, before, mem):
    events = []
    @first.MEM
    def cb(_ctx, addr, size, write, value):
        return first.access(mem, events, addr, size, write, value)
    state = first.State(*before)
    lib.after_821e(C.byref(state), cb, None)
    return tuple(getattr(state, n) for n in FIELDS), events


def call_second(lib, regs, mem):
    events = []
    @second.MEM
    def cb(_ctx, addr, size, write, value):
        return first.access(mem, events, addr, size, write, value)
    state = second.State((C.c_uint32 * 32)(*regs), second.START)
    lib.after_provider_12a50(C.byref(state), cb, None)
    return tuple(state.r), state.pc, events


def call_restore(lib, before, mem):
    events = []
    @first.MEM
    def cb(_ctx, addr, size, write, value):
        return first.access(mem, events, addr, size, write, value)
    state = first.State(*before)
    lib.restore_12a5e_next(C.byref(state), cb, None)
    return tuple(getattr(state, n) for n in FIELDS), events


def run():
    image = first.entry.BIN.read_bytes()
    need(len(image) == 76800 and hashlib.sha256(image).hexdigest() == first.entry.PIN == second.PIN, 'BIN pin')
    table = first.decode(image)
    rows = second.decode(image[second.START-0x8000:second.END-0x8000])
    need(rows == [(0x12a50,4,'lui',10,0x40006000), (0x12a54,2,'addi',11,2,12), (0x12a56,4,'addi',10,10,1024), (0x12a5a,4,'jal',1,0x624a)], 'provider decode')
    rng = random.Random(0x12a5e)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        a = [first.build(tmp, cpp) for cpp in (False, True)]
        b = [second.build(tmp, cpp) for cpp in (False, True)]
        c = [build_restore(tmp, cpp) for cpp in (False, True)]
        bad = [build_restore(tmp, cpp, True) for cpp in (False, True)]
        seen = set()
        for i in range(600):
            sp = [0x1000, 0xfffffff0, 0xffffffd4, 0x40040, rng.getrandbits(32)][i % 5]
            # Includes exact and byte-partial aliases between record and saved slots.
            s0 = [0x2000, (sp+40)&M, (sp+41)&M, (sp+43)&M, rng.getrandbits(32)][i % 5]
            seed = {}
            apply(seed, [(sp+40,4,0x11223344), (sp+44,4,0x55667789),
                         (s0,2,0x1234), (s0+2,1,0x56), (0x4004c,4,0x12345679), (s0+11,1,0)])
            before = (sp,s0,0xabcdef01,1,2,3,4,0x12a26)
            em = seed.copy()
            expected, e1 = first.oracle(table, before, em)
            need(len(e1) == 7 and expected[2] == 0x12a50 and expected[7] == (e1[-1][3] & ~1), 'indirect entry')
            # Each external return supplies its own state and byte-addressed shared RAM effects.
            sp1 = [sp, (sp+1)&M, 0xfffffff8, rng.getrandbits(32)][i%4]
            r1 = (sp1, rng.getrandbits(32), rng.getrandbits(32))
            sp2 = [sp1, (sp1+1)&M, 0xfffffff8, sp][i%4]
            w1 = [(sp2+40,4,0x10203040), (sp2+44,4,0x50607081)]
            r2 = (sp2, rng.getrandbits(32), rng.getrandbits(32), rng.getrandbits(32), rng.getrandbits(32), rng.getrandbits(32), rng.getrandbits(32))
            variant = (i//4)%4
            w2 = [[], [(sp2+45,1,0xbb)], [(sp2+44,4,0)],
                  [(sp2+40,4,0x89abcdef), (sp2+44,4,0x76543210)]][variant]
            expected_saved = [(0x10203040,0x50607081), (0x10203040,0x5060bb81),
                              (0x10203040,0), (0x89abcdef,0x76543210)][variant]
            apply(em,w1)
            regs = [0]*32
            for reg, value in zip(REGS, expected[:7]): regs[reg] = value
            regs[2],regs[8],regs[12] = r1
            er, ep, e2, _ = second.execute(rows, regs, em)
            need((ep,er[1],er[10],er[11]) == (0x18ca4,0x12a5e,0x40006400,(sp1+12)&M), 'second call boundary')
            apply(em,w2)
            restore_input = r2 + (0x12a5e,)
            final, e3 = first.oracle(table, restore_input, em)
            need([x[:3] for x in e3] == [((sp2+44)&M,4,0), ((sp2+40)&M,4,0)], 'restore access order')
            need((final[1],final[2]) == expected_saved, 'independent saved-slot values')
            need(final[0] == (sp2+48)&M and final[7] == (final[2]&~1), 'restore jump')
            seen.add((i%5,i%4,variant))
            for la in a:
                for lb in b:
                    for lc in c:
                        am = seed.copy()
                        got, ev = call_first(la,before,am)
                        need((got,ev) == (expected,e1), 'first stage')
                        # Compare memory separately against the pre-injection oracle state.
                        pre = seed.copy(); first.oracle(table,before,pre)
                        need(am == pre, 'first RAM')
                        apply(am,w1)
                        ar = [0]*32
                        for reg,value in zip(REGS,got[:7]): ar[reg] = value
                        ar[2],ar[8],ar[12] = r1
                        rr,pc,ev2 = call_second(lb,ar,am)
                        need((rr,pc,ev2) == (er,ep,e2), 'second stage')
                        apply(am,w2)
                        out,ev3 = call_restore(lc,restore_input,am)
                        need((out,ev3,am) == (final,e3,em), 'restore differential')
            if i == 0:
                for mutant in bad:
                    mm = em.copy()
                    out, events = call_restore(mutant,restore_input,mm)
                    need((out,events,mm) != (final,e3,em), 'compiled mutation survived')
        need(len(seen) == 80, 'coverage')
        kernel = C.WinDLL('kernel32',use_last_error=True)
        kernel.FreeLibrary.argtypes = [C.c_void_p]; kernel.FreeLibrary.restype = C.c_int
        for lib in a+b+c+bad: need(kernel.FreeLibrary(lib._handle) != 0,'FreeLibrary')
    print('PASS: 600 cases x 8 C11/C++17 triples; two returns; pinned restore; compiled mutants rejected')

if __name__ == '__main__': run()
