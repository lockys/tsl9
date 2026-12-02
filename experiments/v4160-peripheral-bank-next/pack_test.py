#!/usr/bin/env python3
"""Bounded RV32 instruction projection against compiled callback model; offline."""
import ctypes
import hashlib
import importlib.util
import itertools
from pathlib import Path
import random
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('tail', HERE / 'tail_test.py')
tail = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tail)
check, MASK = tail.check, tail.MASK

def decode(data):
    check(len(data) >= 2, 'truncated')
    h = int.from_bytes(data[:2], 'little')
    if h & 3 != 3:
        if h == 0x8082: return (2, 'ret', 0, 0, 0)
        if h & 0xe003 == 0x0002:  # c.slli, RV32 legal nonzero rd/shamt
            d = (h >> 7) & 31
            sh = ((h >> 2) & 31) | ((h >> 12) & 1) << 5
            check(d != 0 and 0 < sh < 32, 'invalid c.slli')
            return (2, 'slli', d, d, sh)
        if h & 0xf003 == 0x8002 and not (h & 0x1000):
            d, s = (h >> 7) & 31, (h >> 2) & 31
            check(d != 0 and s != 0, 'invalid c.mv')
            return (2, 'mv', d, s, 0)
        return tail.decode(data)
    check(len(data) >= 4, 'truncated')
    w = int.from_bytes(data[:4], 'little')
    if w & 0x707f == 0x6013:  # ori
        return (4, 'ori', (w >> 7) & 31, (w >> 15) & 31, tail.signed(w >> 20, 12))
    return tail.decode(data)

EXPECTED = [
 (4,'lbu',12,11,12),(4,'lbu',14,11,11),(2,'slli',12,12,8),(2,'or',12,12,14),
 (4,'lbu',14,11,13),(2,'slli',14,14,16),(2,'or',12,12,14),
 (4,'lbu',14,11,14),(2,'slli',14,14,24),(2,'or',14,14,12),(4,'sw',14,15,392),
 (4,'lbu',12,11,16),(4,'lbu',14,11,15),(2,'slli',12,12,8),(2,'or',12,12,14),
 (4,'lbu',14,11,17),(2,'slli',14,14,16),(2,'or',12,12,14),
 (4,'lbu',14,11,18),(2,'slli',14,14,24),(2,'or',14,14,12),(4,'sw',14,15,396),
 (4,'lw',14,15,384),(4,'ori',14,14,1),(4,'sw',14,15,384),
 (2,'mv',10,13,0),(2,'ret',0,0,0)]

def contract(data):
    pc = 0x18d0e
    rows = []
    while pc < 0x18d5e:
        row = decode(data[pc-0x8000:pc-0x8000+4])
        rows.append((pc,row)); pc += row[0]
    check(pc == 0x18d5e and [r for _,r in rows] == EXPECTED, 'instruction contract mismatch')
    return rows

def interpret(rows,a1,a5,a3,mem):
    r = [0]*32; r[11],r[15],r[13] = a1,a5,a3
    for _,(_,op,d,a,b) in rows:
        if op == 'lbu': r[d] = mem.read((r[a]+b)&MASK,1)
        elif op == 'lw': r[d] = mem.read((r[a]+b)&MASK,4)
        elif op == 'sw': mem.write((r[a]+b)&MASK,4,r[d])
        elif op == 'or': r[d] = r[a] | r[b]
        elif op == 'ori': r[d] = r[a] | (b&MASK)
        elif op == 'slli': r[d] = (r[a] << b)&MASK
        elif op == 'mv': r[d] = r[a]
        elif op == 'ret': break
        else: raise ValueError('unsupported op')
    return [r[10],r[12],r[14]]

def build(folder, cpp, opt, source, name):
    src = folder / (name + '.c'); src.write_text(source, encoding='ascii')
    dll = folder / (name + '.dll')
    cmd = folder / (name + '.cmd')
    flags = '/TP /std:c++17' if cpp else '/TC /std:c11'
    cmd.write_text('@echo off\ncall "'+tail.VCVARS+'" >nul && cl /nologo /LD /W4 /WX /'+opt+' '+flags+' "'+str(src)+'" /Fe:"'+str(dll)+'" /Fo:"'+str(folder/(name+'.obj'))+'" /link /INCREMENTAL:NO\nexit /b %errorlevel%\n', encoding='ascii')
    subprocess.run(['cmd.exe','/d','/c',str(cmd)],cwd=str(folder),check=True)
    lib = ctypes.CDLL(str(dll)); f = lib.pack_model
    f.argtypes = [ctypes.c_uint32]*3 + [tail.READ,tail.WRITE,ctypes.c_void_p,ctypes.POINTER(ctypes.c_uint32)]
    f.restype = None
    return lib

def invoke(lib,a1,a5,a3,mem):
    @tail.READ
    def rd(_,addr,size): return mem.read(addr,size)
    @tail.WRITE
    def wr(_,addr,size,value): mem.write(addr,size,value)
    out = (ctypes.c_uint32*3)()
    lib.pack_model(a1,a5,a3,rd,wr,None,out)
    return list(out)

def main():
    data = tail.BIN.read_bytes()
    check(hashlib.sha256(data).hexdigest() == tail.PIN, 'BIN SHA mismatch')
    rows = contract(data)
    for pc,_ in rows:
        bad = bytearray(data); bad[pc-0x8000] ^= 1
        try: contract(bad)
        except ValueError: continue
        raise ValueError('instruction mutation accepted at %#x' % pc)
    for sample in (b'',b'\x03\xa6',b'\x00\x00'):
        try: decode(sample)
        except ValueError: continue
        raise ValueError('invalid encoding accepted')
    source = (HERE/'pack_model.c').read_text(encoding='ascii')
    mutants = [source.replace('a4 |= 1u;', 'a4 &= ~1u;'),
               source.replace('a1 + 16u, 1', 'a1 + 15u, 1'),
               source.replace('a5 + 392u, 4, a4', 'a5 + 393u, 4, a4')]
    check(all(m != source for m in mutants), 'mutant construction failed')
    with tempfile.TemporaryDirectory(prefix='pack-test-') as tmp:
        folder = Path(tmp)
        libs = [build(folder,cpp,opt,source,('cpp' if cpp else 'c')+opt) for cpp in (False,True) for opt in ('Od','O2')]
        badlibs = [build(folder,False,opt,m,'m%d%s'%(i,opt)) for i,m in enumerate(mutants) for opt in ('Od','O2')]
        killed = [False]*len(badlibs); rng = random.Random(0x18d0e); count = 0
        for a5,delta,a3 in itertools.product((0x40000000,0xfffffe76,0xfffffe78,0xfffffe79,0xfffffff8,0x18b86),range(-16,17),(0,1,0xffffffff,0x12345678)):
            base = (a5+392)&MASK; a1 = (base+delta-11)&MASK
            initial = {(base+i)&MASK:rng.randrange(256) for i in range(-40,48)}
            oracle = tail.Memory(initial); expected = interpret(rows,a1,a5,a3,oracle)
            for lib in libs:
                mem = tail.Memory(initial); got = invoke(lib,a1,a5,a3,mem)
                check((got,mem.trace,mem.data)==(expected,oracle.trace,oracle.data), 'differential mismatch')
            for i,lib in enumerate(badlibs):
                mem = tail.Memory(initial); got = invoke(lib,a1,a5,a3,mem)
                if (got,mem.trace,mem.data)!=(expected,oracle.trace,oracle.data): killed[i] = True
            count += 1
        # Independently pin little-endian byte wrapping for the shared memory helper.
        wrap = tail.Memory({})
        wrap.write(0xfffffffe, 4, 0x12345678)
        check([wrap.data.get(x) for x in (0xfffffffe, 0xffffffff, 0, 1)] == [0x78, 0x56, 0x34, 0x12], 'word wrap byte witness')
        check(wrap.read(0xfffffffe, 4) == 0x12345678, 'word wrap read witness')
        check(all(killed), 'semantic mutant survived')
        print('PASS: SHA, %d instructions and mutations; %d cases x C/C++ Od/O2; %d C mutants rejected' % (len(rows),count,len(killed)))
        # Windows cannot unlink loaded DLLs; free them before TemporaryDirectory cleanup.
        for lib in libs+badlibs: ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(lib._handle))

if __name__ == '__main__': main()
