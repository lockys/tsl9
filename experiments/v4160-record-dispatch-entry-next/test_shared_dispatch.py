#!/usr/bin/env python3
"""Compose the two existing C projections against their pinned instruction oracles."""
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
MASK = first.M
FIELDS = [name for name, _ in first.State._fields_]
REGS = (2, 8, 1, 10, 11, 12, 15)


def inject(mem, sp, s0, a2, writes):
    # Inject selected synthetic effects after assuming the indirect call returns.
    for addr, size, value in writes:
        first.access(mem, [], addr, size, 1, value)
    return sp, s0, a2


def run_case(table, rows, lib1, lib2, before, returned, writes, seed):
    expected_mem = seed.copy()
    expected, ev1 = first.oracle(table, before, expected_mem)
    actual_mem = seed.copy()
    actual_events = []
    @first.MEM
    def cb1(_ctx, addr, size, write, value):
        return first.access(actual_mem, actual_events, addr, size, write, value)
    state = first.State(*before)
    lib1.after_821e(C.byref(state), cb1, None)
    got = tuple(getattr(state, name) for name in FIELDS)
    need((got, actual_events, actual_mem) == (expected, ev1, expected_mem), 'first boundary mismatch')
    # Detect the indirect branch by the executed instruction, not by the target PC,
    # which can alias any other boundary.
    indirect = bool(before[3]) and len(ev1) == 7
    if not indirect:
        return False, None
    need(expected[2] == 0x12a50, 'indirect link')
    esp, es0, ea2 = inject(expected_mem, *returned, writes)
    asp, as0, aa2 = inject(actual_mem, *returned, writes)
    regs = [0] * 32
    for reg, value in zip(REGS, expected[:7]): regs[reg] = value
    regs[2], regs[8], regs[12] = esp, es0, ea2
    oracle = second.execute(rows, regs, expected_mem)
    regs2 = [0] * 32
    for reg, value in zip(REGS, got[:7]): regs2[reg] = value
    regs2[2], regs2[8], regs2[12] = asp, as0, aa2
    state2 = second.State((C.c_uint32 * 32)(*regs2), second.START)
    events2 = []
    @second.MEM
    def cb2(_ctx, addr, size, write, value):
        return first.access(actual_mem, events2, addr, size, write, value)
    lib2.after_provider_12a50(C.byref(state2), cb2, None)
    actual = (tuple(state2.r), state2.pc, events2, actual_mem)
    need(actual == oracle, 'composed provider continuation mismatch')
    need((state2.r[10], state2.r[11], state2.r[12], state2.r[1], state2.pc) ==
         (0x40006400, (asp + 12) & MASK, aa2, 0x12a5e, 0x18ca4), 'next call contract')
    return True, actual


def mutated_provider(tmp, cpp):
    source = (first.HERE / 'after_provider_12a50.c').read_text()
    old = 's->r[11] = s->r[2] + 12u;'
    need(source.count(old) == 1, 'mutation site')
    path = Path(tmp) / ('mut_cpp.cpp' if cpp else 'mut_c.c')
    path.write_text(source.replace(old, 's->r[11] = s->r[2] + 16u;'))
    dll = Path(tmp) / ('mut_cpp.dll' if cpp else 'mut_c.dll')
    bat = Path(tmp) / ('mut_cpp.cmd' if cpp else 'mut_c.cmd')
    vc = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
    flags = '/TP /std:c++17' if cpp else '/TC /std:c11'
    bat.write_text(f'@echo off\ncall "{vc}" >nul && cl /nologo /W4 /WX /LD {flags} "{path}" /link /OUT:"{dll}"\n')
    subprocess.run(['cmd.exe', '/d', '/c', str(bat)], cwd=tmp, check=True)
    lib = C.CDLL(str(dll))
    lib.after_provider_12a50.argtypes = [C.POINTER(second.State), second.MEM, C.c_void_p]
    lib.after_provider_12a50.restype = None
    return lib


def run():
    image = first.entry.BIN.read_bytes()
    need(len(image) == 76800 and hashlib.sha256(image).hexdigest() == first.entry.PIN == second.PIN, 'BIN pin')
    table = first.decode(image)
    rows = second.decode(image[second.START-0x8000:second.END-0x8000])
    need(rows == [(0x12a50,4,'lui',10,0x40006000), (0x12a54,2,'addi',11,2,12),
                  (0x12a56,4,'addi',10,10,1024), (0x12a5a,4,'jal',1,0x624a)], 'provider instructions')
    rng = random.Random(0x821e12a5)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        libs1 = [first.build(tmp, cpp) for cpp in (False, True)]
        libs2 = [second.build(tmp, cpp) for cpp in (False, True)]
        mutants = [mutated_provider(tmp, cpp) for cpp in (False, True)]
        seen = set()
        for case in range(2400):
            sp = [0x1000, 0xfffffff8, 0xffffffd4, 0x40040, rng.getrandbits(32)][case % 5]
            s0 = [0x2000, (sp+12)&MASK, 0xffffffff, 0x40041, rng.getrandbits(32)][case % 5]
            mode = case % 3
            before = (sp, s0, rng.getrandbits(32), 0 if mode == 0 else 1,
                      rng.getrandbits(32), rng.getrandbits(32), rng.getrandbits(32), 0x12a26)
            mem = {}
            def put(addr, size, value): first.access(mem, [], addr, size, 1, value)
            put(sp+44,4,0x12345679); put(sp+40,4,0x87654321)
            put(s0,2,0x4321); put(s0+2,1,0x65); put(s0+11,1,1 if mode == 1 else 0)
            put(0x4004c,4,0x12345679)
            # Reassert branch byte even if stack/record/pointer aliases.
            put(s0+11,1,1 if mode == 1 else 0)
            returned = ([0xffffffff, (sp+28)&MASK, 0x400063f4, rng.getrandbits(32)][case%4],
                        rng.getrandbits(32), rng.getrandbits(32))
            writes = [((sp+44)&MASK,4,0xdeadbeef), ((sp+40)&MASK,4,0xcafebabe),
                      ((returned[0]+12)&MASK,4,rng.getrandbits(32)), (0xffffffff,2,0x5aa5)]
            for lib1, lib2 in ((a, b) for a in libs1 for b in libs2):
                indirect, result = run_case(table, rows, lib1, lib2, before, returned, writes, mem)
                need(indirect == (mode == 2), f'branch coverage case {case}')
                if indirect:
                    seen.add('indirect')
                    if case == 2:
                        # Actually compiled mutated provider must fail the same comparison.
                        for mutant in mutants:
                            try: run_case(table, rows, lib1, mutant, before, returned, writes, mem)
                            except ValueError as exc:
                                need(str(exc) == 'composed provider continuation mismatch', 'wrong negative failure')
                            else: raise ValueError('compiled provider mutation survived')
                else: seen.add('return' if mode == 0 else 'direct')
        need(seen == {'return', 'direct', 'indirect'}, 'missing branch')
        kernel = C.WinDLL('kernel32', use_last_error=True)
        kernel.FreeLibrary.argtypes = [C.c_void_p]; kernel.FreeLibrary.restype = C.c_int
        for lib in libs1 + libs2 + mutants: need(kernel.FreeLibrary(lib._handle) != 0, 'FreeLibrary')
    print('PASS: 2400 cases x 4 language pairs, synthetic return injection, continuation mutation rejected')

if __name__ == '__main__': run()
