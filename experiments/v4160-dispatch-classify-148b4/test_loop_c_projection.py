#!/usr/bin/env python3
"""Compare host C/C++ loop projections against pinned instruction projections."""
import ctypes
import hashlib
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

HERE=Path(__file__).resolve().parent

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,HERE/path)
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

shared=load('shared_c_loop','test_shared_loop.py')
model=load('image_c_loop','test_iteration.py')
U=ctypes.c_uint32
READ=ctypes.CFUNCTYPE(ctypes.c_uint16,ctypes.c_void_p,U)
WRITE=ctypes.CFUNCTYPE(None,ctypes.c_void_p,U,ctypes.c_uint16)


def run_c(dll,sp,s0,bound,cap,initial,fail_write=False):
    mem=dict(initial); events=[]; errors=[]
    @READ
    def get(_,addr):
        try:
            value=shared.get16(mem,addr); events.append(('read',addr,value)); return value
        except Exception as exc:
            errors.append(exc); return 0
    @WRITE
    def put(_,addr,value):
        try:
            if fail_write: raise ValueError('synthetic write failure')
            shared.put16(mem,addr,value); events.append(('write',addr,value))
        except Exception as exc:
            errors.append(exc)
    fn=dll.classify_loop
    fn.argtypes=[U,U,U,U,READ,WRITE,ctypes.c_void_p,ctypes.POINTER(U)]
    fn.restype=ctypes.c_int
    out=(U*5)(); status=fn(sp,s0,bound,cap,get,put,None,out)
    if errors: raise errors[0]
    if status not in (0,1): raise ValueError('unexpected C status')
    if out[4]!=sum(event[0]=='read' for event in events): raise ValueError('C iteration count mismatch')
    return ('capped' if status else 'exit',bound,events,mem,tuple(out[:4]))


class CLoop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        image=model.IMAGE.read_bytes()
        if len(image)!=76800 or hashlib.sha256(image).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('image identity')
        cls.code=image[0x148b4-0x8000:0x1491a-0x8000]
        cls.gate=image[0x1488e-0x8000:0x14892-0x8000]
        if cls.code.hex()!=model.CODE or cls.gate!=shared.GATE: raise ValueError('instruction identity')
        cls.temp=tempfile.TemporaryDirectory(prefix='tsl9-loop-c-')
        folder=Path(cls.temp.name); source=(HERE/'loop_projection.c').read_text(encoding='utf-8')
        variants={'base':source}
        for name,old,new in [('threshold','value <= 2047u','value < 2047u'),
                             ('index','index+1u)&255u','index+1u)&127u'),
                             ('mask','value&4096u','value&8192u'),
                             ('address','sp+24u+2u*mask1','sp+26u+2u*mask1'),
                             ('low_wrap','low+1u)&255u','low+1u)&511u'),
                             ('mask1_wrap','mask1+1u)&255u','mask1+1u)&511u'),
                             ('mask2_wrap','mask2+1u)&255u','mask2+1u)&511u')]:
            if source.count(old)!=1: raise ValueError('mutation anchor '+name)
            variants[name]=source.replace(old,new)
        cls.dlls={}
        for lang,flags in [('c','/TC /std:c11'),('cpp','/TP /std:c++17')]:
            for name,text in variants.items():
                src=folder/(lang+name+'.c'); dll=folder/(lang+name+'.dll'); batch=folder/'build.cmd'
                src.write_text(text,encoding='utf-8')
                batch.write_text('@call "'+str(model.VCVARS)+'" >nul\n@if errorlevel 1 exit /b 1\n@cl /nologo /W4 /LD '+flags+' "'+str(src)+'" /Fe:"'+str(dll)+'"\n@exit /b %errorlevel%\n',encoding='utf-8')
                subprocess.run(['cmd.exe','/d','/c',str(batch)],cwd=folder,check=True,stdout=subprocess.DEVNULL)
                cls.dlls[(lang,name)]=ctypes.CDLL(str(dll))

    @classmethod
    def tearDownClass(cls):
        for dll in cls.dlls.values(): ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(dll._handle))
        cls.dlls.clear()
        for attempt in range(10):
            try:
                cls.temp.cleanup()
                break
            except PermissionError:
                if attempt==9: raise
                time.sleep(0.2)

    def cases(self):
        mem={}; s0=0x20001000
        for i in range(1,257): shared.put16(mem,s0+2*i,(2047,2048,4096,8192,12288,1)[(i-1)%6])
        alias={}; shared.put16(alias,s0+2,4096); shared.put16(alias,s0+4,8192)
        return [(0x20003000,s0,0,0,mem),(0x20003000,s0,2,2,mem),
                (s0-20,s0,2,3,alias),(0x20003000,s0,255,255,mem),
                (0x20003000,s0,256,257,mem)]

    def test_generated_wrap_alias_and_bounds(self):
        # Deterministic varied memory and layout, including modular addresses and
        # byte-level aliasing. Synthetic RAM is not evidence of device reachability.
        state=0xa5c63971
        for case in range(96):
            state=(1664525*state+1013904223)&0xffffffff
            s0=(0xfffffff0,0x20001000,0x00000000)[case%3]
            sp=(s0+(-48,-20,0,24,0x2000)[case%5])&0xffffffff
            bound=(0,1,2,7,63,255,256,257,0xffffffff)[case%9]
            cap=(0,1,2,11,64,255,257)[case%7]
            mem={}
            for i in range(1,257):
                state=(1664525*state+1013904223)&0xffffffff
                value=(0,2047,2048,4096,8192,12288,state&65535)[(i+case)%7]
                shared.put16(mem,s0+2*i,value)
            expected=shared.trace_bound(self.code,self.gate,bound,sp,s0,mem,cap)
            for lang in ('c','cpp'):
                with self.subTest(case=case,lang=lang):
                    self.assertEqual(run_c(self.dlls[(lang,'base')],sp,s0,bound,cap,mem),expected)

    def test_counter_wrap_and_partial_alias(self):
        s0=0x20001000; sp=0x20003000
        for value,which,offset in ((1,1,48),(4096,2,24),(8192,3,36)):
            mem={}
            for i in range(1,257): shared.put16(mem,s0+2*i,value)
            expected=shared.trace_bound(self.code,self.gate,256,sp,s0,mem,257)
            self.assertEqual(expected[0],'capped')
            self.assertEqual(expected[4][which],1)
            self.assertEqual(expected[2][-1],('write',sp+offset,value))
            for lang in ('c','cpp'):
                self.assertEqual(run_c(self.dlls[(lang,'base')],sp,s0,256,257,mem),expected)
                mutant=('low_wrap','mask1_wrap','mask2_wrap')[which-1]
                self.assertNotEqual(run_c(self.dlls[(lang,mutant)],sp,s0,256,257,mem),expected)
        mem={}; shared.put16(mem,s0+2,4096); shared.put16(mem,s0+4,0x2001)
        expected=shared.trace_bound(self.code,self.gate,2,s0-19,s0,mem,2)
        self.assertEqual(expected[2][:3],[('read',s0+2,4096),('write',s0+5,4096),('read',s0+4,1)])
        for lang in ('c','cpp'):
            self.assertEqual(run_c(self.dlls[(lang,'base')],s0-19,s0,2,2,mem),expected)
            with self.assertRaisesRegex(ValueError,'synthetic write failure'):
                run_c(self.dlls[(lang,'base')],s0-19,s0,1,1,mem,fail_write=True)

    def test_instruction_projection_and_mutants(self):
        for lang in ('c','cpp'):
            mismatches={'threshold':0,'index':0,'mask':0,'address':0}
            for sp,s0,bound,cap,mem in self.cases():
                expected=shared.trace_bound(self.code,self.gate,bound,sp,s0,mem,cap)
                self.assertEqual(run_c(self.dlls[(lang,'base')],sp,s0,bound,cap,mem),expected)
                for mutant in mismatches:
                    if run_c(self.dlls[(lang,mutant)],sp,s0,bound,cap,mem)!=expected: mismatches[mutant]+=1
            self.assertTrue(all(mismatches.values()),(lang,mismatches))

if __name__=='__main__': unittest.main()
