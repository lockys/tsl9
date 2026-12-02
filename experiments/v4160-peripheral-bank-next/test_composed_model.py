#!/usr/bin/env python3
"""Compile the C composition and compare it with the five instruction projections."""
import ctypes
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
import full_composition_test as f

FILES = ['composed_model.c', 'bank.c', 'next_fragment.c', 'branch_model.c',
         'tail_model.c', 'pack_model.c']


def build(folder, cpp, opt):
    dll = folder / 'composed.dll'
    batch = folder / 'build.cmd'
    flags = '/TP /std:c++17' if cpp else '/TC /std:c11'
    sources = ' '.join('"%s"' % (f.HERE / name) for name in FILES)
    batch.write_text('@echo off\ncall "' + f.t.VCVARS + '" >nul && cl /nologo /LD /W4 /WX /' + opt + ' ' + flags + ' ' + sources + ' /Fe:"' + str(dll) + '" /link /INCREMENTAL:NO\nexit /b %errorlevel%\n', encoding='ascii')
    subprocess.run(['cmd.exe', '/d', '/c', str(batch)], cwd=str(folder), check=True)
    lib = ctypes.CDLL(str(dll))
    lib.composed_model.argtypes = [ctypes.c_uint32] * 3 + [f.n.READ, f.n.WRITE, ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
    lib.composed_model.restype = None
    return lib


def execute(lib, base, source, statuses, initial, a6):
    mem = f.n.Memory(initial)
    count = 0
    status_reads = next((i + 1 for i, value in enumerate(statuses)
                         if value & (1 << (26 + i))), 3)
    @f.n.READ
    def read(_, address, width):
        nonlocal count
        if count < status_reads:
            f.n.check(address == (base + 8) & f.n.MASK and width == 4, 'status callback order')
            value = statuses[count]
            count += 1
            mem.trace.append(('R', address, width, value))
            return value
        return mem.read(address, width)
    @f.n.WRITE
    def write(_, address, width, value):
        mem.write(address, width, value)
    out = (ctypes.c_uint32 * 7)(*([0xdeadbeef] * 7))
    lib.composed_model(base, source, a6, read, write, None, out)
    result = (out[0],) if out[0] == 4 else tuple(out)
    if out[0] == 4:
        f.n.check(list(out)[1:] == [0xdeadbeef] * 6, 'early output overwrite')
    return result, mem.trace, mem.data


def main():
    data = f.t.BIN.read_bytes()
    f.n.check(hashlib.sha256(data).hexdigest() == f.t.PIN, 'BIN SHA mismatch')
    rows = [f.b.decode_contract(data), f.n.contract(data), f.r.contract(data), f.t.contract(data), f.p.contract(data)]
    cases = list(f.cases())
    for cpp in (False, True):
        for opt in ('Od', 'O2'):
            with tempfile.TemporaryDirectory(prefix='composed-model-', ignore_cleanup_errors=True) as tmp:
                lib = build(Path(tmp), cpp, opt)
                try:
                    for name, base, source, statuses, initial, a6, bank, nonzero in cases:
                        snapshots, result, trace, memory = f.execute(rows, None, base, source, statuses, initial, a6)
                        actual = execute(lib, base, source, statuses, initial, a6)
                        f.n.check(actual == (result, trace, memory), 'composition mismatch: ' + name)
                        f.n.check(snapshots[0][1] == bank, 'bank witness: ' + name)
                        reads = {0: 1, 1: 2, 2: 3, 4: 3}[bank]
                        f.n.check(trace[:reads] == [('R', (base+8)&f.n.MASK, 4, v) for v in statuses[:reads]], 'status witness: ' + name)
                        if bank == 4:
                            f.n.check(len(trace) == 3 and result == (4,), 'early exit: ' + name)
                        else:
                            f.n.check(bool(snapshots[1][3]) == nonzero, 'branch witness: ' + name)
                        if name in ('alias-next', 'wrap-zero', 'wrap-word'):
                            addr = (base + 384) & f.n.MASK
                            f.n.check(trace[1:5] == [('R', addr, 4, 0xffffffff), ('W', addr, 4, 1), ('R', addr, 1, 1), ('R', (addr+1)&f.n.MASK, 1, 0)], 'alias witness: ' + name)
                            branch_end, tail_end = snapshots[2][-1], snapshots[3][-1]
                            f.n.check(trace[branch_end-1] == ('R', addr, 4, 1), 'next-to-branch alias: ' + name)
                            tail_write = trace[branch_end]
                            f.n.check(tail_write[:3] == ('W', addr, 4) and ('R', addr, 4, tail_write[3]) in trace[tail_end:], 'tail-to-pack alias: ' + name)
                finally:
                    ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(lib._handle))
    print('PASS: five instruction contracts; %d cases x C11/C++17 Od/O2; shared memory and ordered callbacks' % len(cases))

if __name__ == '__main__':
    main()
