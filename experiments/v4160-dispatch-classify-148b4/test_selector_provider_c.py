#!/usr/bin/env python3
"""Differential C/decoder test: selector, injected calls, shared-memory loop."""
import ctypes
import hashlib
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
HERE=Path(__file__).resolve().parent
M=0xffffffff

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,HERE/path)
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod

base=load('selector_c_env','test_iteration.py')
selector=load('selector_c_decoder','value_dispatch_14800.py')
three=load('selector_c_three','three_call_projection.py')
shared=load('selector_c_shared','test_shared_loop.py')
U=ctypes.c_uint32
READ16=ctypes.CFUNCTYPE(ctypes.c_uint16,ctypes.c_void_p,U)
WRITE16=ctypes.CFUNCTYPE(None,ctypes.c_void_p,U,ctypes.c_uint16)
READ32=ctypes.CFUNCTYPE(U,ctypes.c_void_p,U)
PROVIDER=ctypes.CFUNCTYPE(None,ctypes.c_void_p,U,U,U,U,U,ctypes.POINTER(U),ctypes.POINTER(U))


def effect(target,ret,args,s2,s3,ram,mode):
    if mode in ('fill','slot') and ret==0x1485a:
        dest,val,count=args
        if mode=='fill':
            for i in range(count): ram[(dest+i)&M]=val&255
        else: three.put32(ram,dest,0x2223)
    if mode=='registers':
        if ret==0x1485a: return 9,s3
        if ret==0x14866: return 10,0x50000
        if ret==0x14876: return 0x12340000,s3
    if mode=='clobber' and ret==0x14876: return 0,s3
    return s2,s3


def expected(s0,sp,length,cap,initial,mode):
    pc,value,reads=selector.run(selector.CODE,s0,initial)
    events=[('read16',a,v) for a,v in reads]; calls=[]; word=[]
    out=[value,0,0,0,0,0,0,0]
    if pc!=0x14848: return pc,out,dict(initial),events,word,calls
    def provider(target,ret,args,s2,s3,ram):
        calls.append((target,ret,*args,s2,s3))
        return effect(target,ret,args,s2,s3,ram,mode)
    word,_,regs,end,mem,s3=three.run(three.CODE,three.prefix.CODE,length,sp,initial,provider)
    if end!=0x1488e: raise ValueError('decoder end')
    status,bound,loop_events,mem,counts=shared.trace_bound(bytes.fromhex(base.CODE),shared.GATE,regs[0],sp,s0,mem,cap)
    out=[value,bound,*counts,len([e for e in loop_events if e[0]=='read']),s3]
    # counts already include four registers, followed by the iteration count.
    events += [(('read16' if typ=='read' else 'write16'),addr,val) for typ,addr,val in loop_events]
    return (0x1488e if status=='capped' else 0x14892),out,mem,events,word,calls


def execute(dll,s0,sp,length,cap,initial,mode):
    mem=dict(initial); events=[]; word=[]; calls=[]; errors=[]
    @READ16
    def read16(_,a):
        try:
            v=shared.get16(mem,a); events.append(('read16',a,v)); return v
        except Exception as exc: errors.append(exc); return 0
    @WRITE16
    def write16(_,a,v):
        try: shared.put16(mem,a,v); events.append(('write16',a,v))
        except Exception as exc: errors.append(exc)
    @READ32
    def read32(_,a):
        try: v=three.get32(mem,a); word.append((a,v)); return v
        except Exception as exc: errors.append(exc); return 0
    @PROVIDER
    def provider(_,target,ret,dest,val,count,s2,s3):
        try:
            args=(dest,val,count); calls.append((target,ret,*args,s2[0],s3[0]))
            a,b=effect(target,ret,args,s2[0],s3[0],mem,mode); s2[0]=a; s3[0]=b
        except Exception as exc: errors.append(exc)
    result=(U*8)(); fn=dll.selector_provider
    fn.argtypes=[U,U,U,U,READ16,WRITE16,READ32,PROVIDER,ctypes.c_void_p,ctypes.POINTER(U)]; fn.restype=U
    pc=fn(s0,sp,length,cap,read16,write16,read32,provider,None,result)
    if errors: raise errors[0]
    return pc,list(result),mem,events,word,calls


class SelectorProviderC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        image=base.IMAGE.read_bytes()
        if len(image)!=76800 or hashlib.sha256(image).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('image identity')
        for addr,data in ((0x14800,selector.CODE),(0x14848,three.CODE),(0x1486a,three.prefix.CODE),(0x1488e,shared.GATE),(0x148b4,bytes.fromhex(base.CODE))):
            if image[addr-0x8000:addr-0x8000+len(data)]!=data: raise ValueError('instruction identity')
        cls.tmp=tempfile.TemporaryDirectory(prefix='tsl9-selector-c-'); folder=Path(cls.tmp.name)
        source=(HERE/'selector_provider_projection.c').read_text(encoding='utf-8')
        variants={'base':source}
        for name,old,new in [('selector','value==4096u','value==4097u'),('target','read32(ctx,s3+72u)&~1u','read32(ctx,s3+72u)'),('dest','sp+48u,0u,112u','sp+50u,0u,112u'),('bound','bound=s2>>17','bound=s2>>16')]:
            if old not in source: raise ValueError('mutation anchor')
            variants[name]=source.replace(old,new,1)
        cls.dlls={}
        for lang,flag in [('c','/TC /std:c11'),('cpp','/TP /std:c++17')]:
            for name,text in variants.items():
                src=folder/(lang+name+'.c'); dll=folder/(lang+name+'.dll'); batch=folder/'build.cmd'; src.write_text(text,encoding='utf-8')
                batch.write_text('@call "'+str(base.VCVARS)+'" >nul\n@if errorlevel 1 exit /b 1\n@cl /nologo /W4 /LD '+flag+' "'+str(src)+'" "'+str(HERE/'loop_projection.c')+'" /Fe:"'+str(dll)+'"\n@exit /b %errorlevel%\n',encoding='utf-8')
                subprocess.run(['cmd.exe','/d','/c',str(batch)],cwd=folder,check=True,stdout=subprocess.DEVNULL)
                cls.dlls[lang,name]=ctypes.CDLL(str(dll))

    @classmethod
    def tearDownClass(cls):
        for dll in cls.dlls.values(): ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(dll._handle))
        cls.dlls.clear()
        for attempt in range(10):
            try: cls.tmp.cleanup(); break
            except PermissionError:
                if attempt==9: raise
                time.sleep(0.2)

    def test_all_selector_values(self):
        s0=0x1000; sp=0x2000; mem={}; three.put32(mem,0x40048,0x12345)
        for value in range(65536):
            shared.put16(mem,s0+2,value)
            expected_pc,_,_=selector.run(selector.CODE,s0,mem)
            for lang in ('c','cpp'):
                pc,out,_,events,word,calls=execute(self.dlls[lang,'base'],s0,sp,2,0,mem,'noop')
                self.assertEqual(pc,0x14892 if expected_pc==0x14848 else expected_pc,(lang,value))
                self.assertEqual(out[0],value)
                self.assertEqual(len(calls),3 if expected_pc==0x14848 else 0)

    def test_composition_and_mutants(self):
        cases=[]
        for value,length,cap,mode in [(0,6,3,'noop'),(4096,6,3,'noop'),(8192,6,3,'noop'),(1,2,0,'noop'),(1,6,2,'noop'),(1,512,257,'noop'),(1,513,257,'noop'),(1,514,257,'noop'),(1,514,257,'clobber'),(1,6,4,'registers')]:
            s0=0x20001000; sp=0x20002000; mem={}; three.put32(mem,0x40048,0x12345); three.put32(mem,0x50048,0x3333)
            for i in range(1,260): shared.put16(mem,s0+2*i,(i*0x1011)&65535)
            shared.put16(mem,s0+2,value); cases.append((s0,sp,length,cap,mem,mode))
        mem={}; three.put32(mem,0x40048,0x12345)
        shared.put16(mem,0,1); shared.put16(mem,2,0x2000)
        cases.append((0xfffffffe,0xffffffd0,6,2,mem,'noop'))
        # The first provider's destination aliases the pointer slot or source.
        for s0,sp,mode in ((0x50000,0x40018,'slot'),(0x21000+46,0x21000,'fill')):
            mem={}; three.put32(mem,0x40048,0x1111)
            for i in range(1,260): shared.put16(mem,s0+2*i,(i*123)&65535)
            shared.put16(mem,s0+2,1); cases.append((s0,sp,6,4,mem,mode))
        for lang in ('c','cpp'):
            caught={name:False for name in ('selector','target','dest','bound')}
            for args in cases:
                want=expected(*args)
                self.assertEqual(execute(self.dlls[lang,'base'],*args),want,(lang,args[:4],args[-1]))
                for name in caught:
                    try: got=execute(self.dlls[lang,name],*args)
                    except KeyError: got='unexpected read'
                    if got!=want: caught[name]=True
            self.assertTrue(all(caught.values()),(lang,caught))

if __name__=='__main__': unittest.main()
