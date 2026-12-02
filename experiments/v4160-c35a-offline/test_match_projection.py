"""Host-compiled C differential against bounded BIN decoders and oracles."""
import ctypes as ct
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import probe
import scan_match_prefix as prefix
import scan_match_nonzero_call as call
import scan_match_zero_tail as tail
import test_scan_match_nonzero_call as calls
import test_scan_match_zero_tail as tails

HERE = Path(__file__).resolve().parent
VCVARS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
U = ct.c_uint32
MEM = ct.CFUNCTYPE(ct.c_int, ct.c_void_p, U, U, ct.c_uint, ct.c_int, ct.POINTER(U))
PROVIDER = ct.CFUNCTYPE(ct.c_int, ct.c_void_p, U, ct.POINTER(U), ct.POINTER(U))
STEP = ct.CFUNCTYPE(None, ct.c_void_p, U)

class State(ct.Structure):
    _fields_ = [('r', U * 32), ('pc', U), ('context', ct.c_void_p),
                ('mem', MEM), ('provider', PROVIDER), ('step', STEP)]

def compile_lib(directory, source, name, lang, opt):
    src = directory / (name + '.c')
    src.write_text(source, encoding='ascii')
    dll = directory / (name + ('.dll' if os.name == 'nt' else '.so'))
    if os.name == 'nt':
        flags = '/TC /std:c11' if lang == 'c' else '/TP /std:c++17'
        batch = directory / (name + '.cmd')
        batch.write_text('@echo off\ncall "' + VCVARS + '" >nul || exit /b 1\n'
            'cl /nologo /LD ' + flags + ' ' + ('/Od' if opt == '0' else '/O2') +
            ' "' + str(src) + '" /Fe:"' + str(dll) + '" /link /EXPORT:match_projection\n', encoding='ascii')
        cmd = ['cmd.exe', '/d', '/c', str(batch)]
    else:
        compiler = shutil.which('cc' if lang == 'c' else 'c++')
        if not compiler: raise RuntimeError('host compiler not found: ' + lang)
        cmd = [compiler, '-shared', '-fPIC', '-x', lang, '-std=' + ('c11' if lang == 'c' else 'c++17'), '-O' + opt, str(src), '-o', str(dll)]
    subprocess.run(cmd, cwd=directory, check=True, capture_output=True, timeout=120)
    lib = ct.CDLL(str(dll))
    lib.match_projection.argtypes = [ct.POINTER(State)]
    lib.match_projection.restype = ct.c_int
    return lib

def fixture(slot, payload, alias=False):
    r = [(0x1020304 * i) & 0xffffffff for i in range(32)]
    r[0]=0; r[2]=0x1000; r[3]=0x2000; r[8]=slot; r[9]=0x5000
    mem = {}
    for a in (0x1004,0x1008,0x100c,0x40068,0x4005c,
              0x5000+slot*12+4,0x5000+slot*12+8,
              0x6004,0x6008,0x600c,0x7004,0x7008,0x700c):
        tails.put(mem,a,0x12345679)
    tails.put(mem,0x20a6,0xe3,1); tails.put(mem,0x30a6,0xb7,1)
    if alias and not payload:
        r[2]=0x5000+slot*12
        tails.put(mem,r[2]+12,0x12345679)
    tails.put(mem,0x5000+slot*12+8,payload)
    # Return provider changes all the ABI-sensitive registers and RAM.
    live = r.copy(); live[1]=0xaabbccdd; live[2]=0x7000 if alias else 0x6000
    live[3]=0x3000; live[8]=33; live[9]=(0x7000-12*33)&0xffffffff
    return r, mem, live

def python_expected(code, regs, memory, live, mode, deny_read=(), deny_write=(), remove_after=None):
    def provider(target, r, ram):
        r[:] = live; ram[0x30a6] = 0x91
        if remove_after is not None: ram.pop(remove_after, None)
        return 0x90e0 if mode == 'return' else 0xdeadbeee
    try:
        first = call.execute(code, regs, memory, deny_read)
        pc, r, mem, ev, trace = first
        if trace[-1] == 0x90de:
            r = list(r); pc = provider(pc,r,mem)
            if mode != 'return': return (2 if mode == 'stop' else 3, pc, tuple(r), mem, ev, trace)
        try:
            pc,r,mem,ev2,tr2 = tail.execute(code,r,mem,deny_read,deny_write)
            return (0,pc,r,mem,ev+ev2,trace+tr2)
        except tail.Fault as e:
            return (1,e.pc,e.regs,e.mem,ev+e.events,trace+e.trace)
    except prefix.Fault as e:
        return (1,e.pc,e.regs,e.mem,e.events,e.trace)

def host(lib, regs, memory, live, mode, dr=(), dw=(), remove_after=None, fail_at=None):
    ram=dict(memory); events=[]; trace=[]; targets=[]
    @MEM
    def access(ctx, pc, addr, width, write, value):
        events.append(('write' if write else 'read',pc,addr,width))
        aa=[(addr+i)&0xffffffff for i in range(width)]
        if pc == fail_at or any(a not in ram or a in (dw if write else dr) for a in aa): return 1
        if write:
            for i,a in enumerate(aa): ram[a]=(value[0]>>(8*i))&255
        else: value[0]=sum(ram[a]<<(8*i) for i,a in enumerate(aa))
        return 0
    @PROVIDER
    def provider(ctx, target, r, nextpc):
        targets.append((target,tuple(r[i] for i in range(32)),dict(ram)))
        for i,v in enumerate(live): r[i]=v
        ram[0x30a6]=0x91
        if remove_after is not None: ram.pop(remove_after, None)
        nextpc[0]=0x90e0 if mode=='return' else 0xdeadbeee
        return int(mode!='stop')
    @STEP
    def step(ctx, pc): trace.append(pc)
    s=State((U*32)(*regs),0,None,access,provider,step)
    status=lib.match_projection(ct.byref(s))
    return (status,s.pc,tuple(s.r),ram,tuple(events),tuple(trace)), targets

class MatchProjection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw=(probe.ROOT/probe.BIN).read_bytes()
        cls.code={**prefix.code_from_bin(raw), **tail.code_from_bin(raw)}
        cls.tmp=tempfile.TemporaryDirectory(prefix='match-projection-')
        cls.libs={}
        source=(HERE/'match_projection.c').read_text(encoding='ascii')
        mutants={'good':None,
                 'stride':('STEP(0x90e0); r[15]=12;', 'STEP(0x90e0); r[15]=8;'),
                 'width':('READ(0x90f2,r[3]+166,1,r[10]);','READ(0x90f2,r[3]+166,4,r[10]);'),
                 'store-order':('ZERO(0x90fe,r[9]+4);\n    ZERO(0x9102,r[9]+8);','ZERO(0x90fe,r[9]+8);\n    ZERO(0x9102,r[9]+4);'),
                 'link':('r[1]=0x90e0;', 'r[1]=0x90e2;'),
                 'a0':('s->pc=next;\n        returned=', 'r[10]=0; s->pc=next;\n        returned=')}
        for variant, change in mutants.items():
            text=source
            if change:
                if source.count(change[0])!=1: raise ValueError('mutant marker')
                text=source.replace(*change)
            for lang in ('c','c++'):
                for opt in ('0','2'):
                    name=variant+'-'+lang.replace('+','p')+opt
                    cls.libs[variant,lang,opt]=compile_lib(Path(cls.tmp.name),text,name,lang,opt)
    @classmethod
    def tearDownClass(cls):
        if os.name=='nt':
            import _ctypes
            for lib in cls.libs.values(): _ctypes.FreeLibrary(lib._handle)
        cls.libs.clear(); cls.tmp.cleanup()

    def test_differential(self):
        for slot in range(15):
            for payload in (0,0x12345679):
                for alias in (False,True):
                    r,mem,live=fixture(slot,payload,alias)
                    for mode in (('return','stop','wrong') if payload else ('return',)):
                        expected=python_expected(self.code,r,mem,live,mode)
                        self.assertEqual(expected[0], {'return':0, 'stop':2, 'wrong':3}[mode])
                        for lang in ('c','c++'):
                            for opt in ('0','2'):
                                with self.subTest(slot=slot,payload=payload,alias=alias,mode=mode,lang=lang,opt=opt):
                                    actual, targets=host(self.libs['good',lang,opt],r,mem,live,mode)
                                    self.assertEqual(actual,expected)
                                    boundary=call.execute(self.code,r,mem)
                                    self.assertEqual(targets,[(boundary[0],boundary[1],boundary[2])] if payload else [])

    def test_faults(self):
        for payload in (0,0x12345679):
            for alias in (False,True):
                r,mem,live=fixture(2,payload,alias)
                baseline=python_expected(self.code,r,mem,live,'return')
                self.assertEqual(baseline[0],0)
                for kind,pc,addr,width in baseline[4]:
                    for i in range(width):
                        bad=(addr+i)&0xffffffff
                        dr=(bad,) if kind=='read' else ()
                        dw=(bad,) if kind=='write' else ()
                        expected=python_expected(self.code,r,mem,live,'return',dr,dw)
                        self.assertEqual(expected[0],1)
                        # Address-wide denial can hit an earlier aliased access;
                        # do not claim that as coverage of this later instruction.
                        if expected[1] != pc:
                            continue
                        self.assertEqual(expected[4][-1],(kind,pc,addr,width))
                        committed=dict(mem)
                        if 0x90de in expected[5]: committed[0x30a6]=0x91
                        for op,_,address,n in expected[4][:-1]:
                            if op=='write':
                                for j in range(n): committed[(address+j)&0xffffffff]=0
                        self.assertEqual(expected[3],committed)
                        for lang in ('c','c++'):
                            for opt in ('0','2'):
                                with self.subTest(payload=payload,alias=alias,pc=pc,byte=i,lang=lang,opt=opt):
                                    self.assertEqual(host(self.libs['good',lang,opt],r,mem,live,'return',dr,dw)[0],expected)
                        # Remove after provider if its RAM write would restore this byte.
                        post = bad if payload and bad == 0x30a6 else None
                        missing=dict(mem)
                        if post is None: missing.pop(bad, None)
                        expected_missing=python_expected(self.code,r,missing,live,'return',remove_after=post)
                        if expected_missing[1] != pc:
                            continue  # earlier aliased access; not this PC's coverage
                        self.assertEqual((expected_missing[0],expected_missing[4][-1]),(1,(kind,pc,addr,width)))
                        for lang in ('c','c++'):
                            for opt in ('0','2'):
                                self.assertEqual(host(self.libs['good',lang,opt],r,missing,live,'return',remove_after=post)[0],expected_missing)

    def test_real_compiled_mutants(self):
        r,mem,live=fixture(1,0x12345679,False)
        expected=python_expected(self.code,r,mem,live,'return')
        for variant in ('stride','width','store-order'):
            for lang in ('c','c++'):
                for opt in ('0','2'):
                    with self.subTest(variant=variant,lang=lang,opt=opt):
                        actual,_=host(self.libs[variant,lang,opt],r,mem,live,'return')
                        self.assertNotEqual(actual,expected)
                        if variant == 'width':
                            self.assertEqual((actual[0],actual[1],actual[4][-1]),
                                             (1,0x90f2,('read',0x90f2,0x30a6,4)))
                        elif variant == 'stride':
                            self.assertEqual((actual[0],actual[1],actual[4][-1]),
                                             (1,0x90fe,('write',0x90fe,0x6f80,4)))
                        else:
                            self.assertEqual(actual[0],0)
                            self.assertEqual(actual[4][5:7], (('write',0x90fe,0x7008,4),('write',0x9102,0x7004,4)))
                            expected_fault=python_expected(self.code,r,mem,live,'return',deny_write=(0x7008,))
                            mutant_fault,_=host(self.libs[variant,lang,opt],r,mem,live,'return',fail_at=0x9102)
                            self.assertEqual((expected_fault[0],expected_fault[1]),(1,0x9102))
                            self.assertEqual((mutant_fault[0],mutant_fault[1]),(1,0x9102))
                            self.assertEqual(bytes(expected_fault[3][0x7004+i] for i in range(4)),bytes(4))
                            self.assertEqual(bytes(mutant_fault[3][0x7008+i] for i in range(4)),bytes(4))
                            self.assertNotEqual(mutant_fault,expected_fault)

    def test_provider_boundary_mutants(self):
        r,mem,live=fixture(1,0x12345679)
        boundary=call.execute(self.code,r,mem)
        expected=(boundary[0],boundary[1],boundary[2])
        for variant,index in (('link',1),('a0',10)):
            for lang in ('c','c++'):
                for opt in ('0','2'):
                    result,observed=host(self.libs[variant,lang,opt],r,mem,live,'return')
                    self.assertEqual(result,python_expected(self.code,r,mem,live,'return'))
                    self.assertEqual(len(observed),1)
                    self.assertNotEqual(observed[0],expected)
                    self.assertEqual(observed[0][0],expected[0])
                    self.assertEqual(observed[0][2],expected[2])
                    self.assertNotEqual(observed[0][1][index],expected[1][index])

    def test_independent_oracles(self):
        for slot in range(15):
            for payload in (0,0x12345679):
                r,mem,live=fixture(slot,payload)
                first=calls.oracle(r,mem)
                if payload:
                    changed=dict(first[2]); changed[0x30a6]=0x91
                    second=tails.oracle(live,changed)
                else:
                    second=tails.oracle(first[1],first[2])
                expected=(0,)+second[:3]+(first[3]+second[3],first[4]+second[4])
                self.assertEqual(python_expected(self.code,r,mem,live,'return'),expected)

if __name__=='__main__': unittest.main()
