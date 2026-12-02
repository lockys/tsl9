#!/usr/bin/env python3
"""Five bounded instruction projections versus compiled C/C++ composition."""
import ctypes
import hashlib
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

n = load('test_next_fragment', 'test_next_fragment.py')
b = load('bank_test_full_probe', 'test.py')
r = load('branch_full_probe', 'test_branch_model.py')
t = load('tail_full_probe', 'tail_test.py')
p = load('pack_full_probe', 'pack_test.py')


def build(folder, filename, cpp, opt, mutation=None):
    name = Path(filename).stem
    source = HERE / filename
    if mutation:
        old, new = mutation
        text = source.read_text(encoding='ascii')
        n.check(text.count(old) == 1, 'mutant anchor: ' + filename)
        source = folder / ('mutant_' + filename)
        source.write_text(text.replace(old, new), encoding='ascii')
        name = 'mutant_' + name
    dll = folder / (name + '.dll')
    batch = folder / (name + '.cmd')
    flags = '/TP /std:c++17' if cpp else '/TC /std:c11'
    batch.write_text('@echo off\ncall "' + t.VCVARS + '" >nul && cl /nologo /LD /W4 /WX /' + opt + ' ' + flags + ' "' + str(source) + '" /Fe:"' + str(dll) + '" /Fo:"' + str(folder / (name + '.obj')) + '" /link /INCREMENTAL:NO\nexit /b %errorlevel%\n', encoding='ascii')
    subprocess.run(['cmd.exe', '/d', '/c', str(batch)], cwd=str(folder), check=True)
    return ctypes.CDLL(str(dll))


def configure(libs):
    bank, nxt, branch, tail, pack = libs
    bank.select_bank.argtypes = [ctypes.c_uint32, b.CALLBACK, ctypes.c_void_p]
    bank.select_bank.restype = ctypes.c_uint32
    nxt.next_fragment.argtypes = [ctypes.c_uint32]*3 + [n.READ, n.WRITE, ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
    branch.branch_model.argtypes = [ctypes.POINTER(ctypes.c_uint32), n.READ, ctypes.c_void_p]
    tail.tail_model.argtypes = [ctypes.c_uint32]*3 + [n.READ, n.WRITE, ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
    pack.pack_model.argtypes = [ctypes.c_uint32]*3 + [n.READ, n.WRITE, ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]


def execute(rows, libs, base, source, statuses, initial, a6):
    mem = n.Memory(initial)
    snapshots = []
    if libs is None:
        selected, reads, boundary = b.interpret(rows[0], base, statuses, 0x20001000)
        mem.trace.extend(('R', addr, 4, value) for addr, value in reads)
        n.check(boundary == (b.RET if selected == 4 else 0x18cc6), 'bank boundary')
    else:
        seen = []
        @b.CALLBACK
        def status(_, address):
            index = len(seen)
            value = statuses[index] if index < len(statuses) else 0
            seen.append((address, value))
            mem.trace.append(('R', address, 4, value))
            return value
        selected = libs[0].select_bank(base, status, None)
        n.check(len(seen) <= len(statuses), 'status sequence exhausted')
    snapshots.append(('bank', selected, len(mem.trace)))
    if selected == 4:
        return snapshots, (4,), mem.trace, mem.data
    n.check(selected in (0, 1, 2), 'invalid bank')
    if libs is None:
        a5, a4, a2, a0 = n.interpret(rows[1], base, source, selected, mem)
    else:
        a5, a4, a2, a0 = n.invoke(libs[1], base, source, selected, mem)
    snapshots.append(('next', a5, a4, a2, a0, len(mem.trace)))
    regs = [a0, source, a2, a4, a5, a6]
    regs = r.interpret(rows[2], regs, mem) if libs is None else r.invoke(libs[2], regs, mem)
    snapshots.append(('branch', *regs, len(mem.trace)))
    out = t.interpret(rows[3], regs[1], regs[4], regs[3], mem) if libs is None else t.invoke(libs[3], regs[1], regs[4], regs[3], mem)
    snapshots.append(('tail', *out, len(mem.trace)))
    out = p.interpret(rows[4], regs[1], regs[4], selected, mem) if libs is None else p.invoke(libs[4], regs[1], regs[4], selected, mem)
    snapshots.append(('pack', *out, len(mem.trace)))
    # a1/a5 unchanged, a6 comes from the branch, a3 is the selected bank.
    return snapshots, (out[0], regs[1], out[1], selected, out[2], regs[4], regs[5]), mem.trace, mem.data


def cases():
    # Every status sequence is externally supplied only for bank-stage reads.
    for selected, statuses in [(0, (1<<26, 0, 0)), (1, (0, 1<<27, 0)),
                               (2, (0, 0, 1<<28)), (4, (0, 0, 0))]:
        for nonzero in (False, True):
            base, source = 0x1000, 0x2000
            initial = {source+i: (i*17+3)&255 for i in range(24)}
            initial[source+8] = int(nonzero)
            yield ('bank%d-branch%d' % (selected, nonzero), base, source, statuses, initial, 0x9abcdef0, selected, nonzero)
    # Two address-wrap cases also alias next/branch and tail/pack accesses.
    for name, base, source, addr in [('wrap-zero', 0xfffffe80, 0xfffffff8, 0),
                                     ('wrap-word', 0xfffffe7f, 0xfffffff7, 0xffffffff)]:
        yield (name, base, source, (1<<26, 0, 0),
               {(addr+i)&n.MASK: 0xff for i in range(4)}, 0x9abcdef0, 0, True)
    # next store of 1 overwrites four FF bytes, including the subsequent a2/a0 loads.
    yield ('alias-next', 0x1000, 0x1178, (1<<26, 0, 0),
           {0x1180+i: 0xff for i in range(4)}, 0x9abcdef0, 0, True)


def verify(rows, libs):
    count = 0
    for name, base, source, statuses, initial, a6, bank, nonzero in cases():
        expected = execute(rows, None, base, source, statuses, initial, a6)
        actual = execute(rows, libs, base, source, statuses, initial, a6)
        n.check(actual == expected, 'composition mismatch: ' + name)
        snapshots, result, trace, _ = actual
        n.check(snapshots[0][1] == bank, 'bank witness: ' + name)
        count_reads = {0: 1, 1: 2, 2: 3, 4: 3}[bank]
        n.check(trace[:count_reads] == [('R', (base+8)&n.MASK, 4, v) for v in statuses[:count_reads]], 'fresh status witness: ' + name)
        if bank == 4:
            n.check(result == (4,) and len(snapshots) == 1 and len(trace) == 3, 'early return witness')
        else:
            n.check(bool(snapshots[1][3]) == nonzero, 'branch witness: ' + name)
            n.check(result[0] == bank, 'return witness: ' + name)
            if not nonzero:
                n.check(result[-1] == a6, 'a6 preservation')
            else:
                branch_end = snapshots[2][-1]
                n.check(result[-1] == trace[branch_end-1][3], 'a6 branch handoff')
        if name in ('alias-next', 'wrap-zero', 'wrap-word'):
            addr = (base + 384) & n.MASK
            n.check(trace[1:5] == [('R',addr,4,0xffffffff), ('W',addr,4,1),
                                   ('R',addr,1,1), ('R',(addr+1)&n.MASK,1,0)], 'independent alias witness: ' + name)
            n.check(snapshots[1][3:5] == (1, 0), 'alias register witness')
            branch_start, branch_end = snapshots[1][-1], snapshots[2][-1]
            n.check(trace[branch_start:branch_end][-1] == ('R', addr, 4, 1), 'next-to-branch alias: ' + name)
            tail_start, pack_start = snapshots[2][-1], snapshots[3][-1]
            tail_write = trace[tail_start]
            n.check(tail_write[0:3] == ('W', addr, 4), 'tail write witness: ' + name)
            n.check(('R', addr, 4, tail_write[3]) in trace[pack_start:], 'tail-to-pack alias: ' + name)
        count += 1
    return count


def verify_mutants(rows, libs, folder, files, cpp, opt):
    # The named case is mandatory, not merely one possible random detection.
    mutants = [
        (0, ('#ifdef MUTANT_CACHE', '#if 1'), 'bank1-branch0'),
        (1, ('& UINT32_C(1)', '& UINT32_C(0)'), 'alias-next'),
        (2, ('#ifndef MUTANT_REORDER', '#if 0'), 'bank0-branch0'),
        (3, ('#ifdef TAIL_MUTANT', '#if 1'), 'bank0-branch0'),
        (4, ('a4 |= 1u;', 'a4 |= 2u;'), 'bank0-branch0'),
    ]
    all_cases = {case[0]: case[1:6] for case in cases()}
    for index, mutation, case_name in mutants:
        mutant = build(folder, files[index], cpp, opt, mutation)
        try:
            mixed = list(libs)
            mixed[index] = mutant
            configure(mixed)
            args = all_cases[case_name]
            expected = execute(rows, None, *args)
            actual = execute(rows, mixed, *args)
            n.check(actual != expected, 'integrated mutant escaped: ' + files[index] + ' / ' + case_name)
        finally:
            ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(mutant._handle))


def main():
    data = t.BIN.read_bytes()
    n.check(hashlib.sha256(data).hexdigest() == t.PIN, 'BIN SHA mismatch')
    rows = [b.decode_contract(data), n.contract(data), r.contract(data), t.contract(data), p.contract(data)]
    counts = [len(x) for x in rows]
    files = ['bank.c', 'next_fragment.c', 'branch_model.c', 'tail_model.c', 'pack_model.c']
    for cpp in (False, True):
        for opt in ('Od', 'O2'):
            with tempfile.TemporaryDirectory(prefix='full-composition-probe-', ignore_cleanup_errors=True) as tmp:
                libs = []
                try:
                    for filename in files:
                        libs.append(build(Path(tmp), filename, cpp, opt))
                    configure(libs)
                    count = verify(rows, libs)
                    verify_mutants(rows, libs, Path(tmp), files, cpp, opt)
                finally:
                    for lib in libs:
                        ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(lib._handle))
    print('PASS: SHA, five instruction contracts %s; %d cases x C11/C++17 Od/O2; five compiled integrated mutants detected in designated cases' % (counts, count))
    print('Scope: composed segment projections, synthetic successful memory and bank status; not a full CPU')

if __name__ == '__main__':
    main()
