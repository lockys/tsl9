#!/usr/bin/env python3
"""Check three special selector paths against pinned original instructions."""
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

env=load('special_env','test_iteration.py')
dec=load('special_decoder','special_selector_projection.py')
selector=load('special_selector','value_dispatch_14800.py')
U=ctypes.c_uint32
class Regs(ctypes.Structure): _fields_=[('a0',U),('a1',U),('a2',U)]
CALL=ctypes.CFUNCTYPE(None,ctypes.c_void_p,U,U,ctypes.POINTER(Regs))

def effect(target,ret,a0,a1,a2):
    return ((a0+target)&M,(a1+ret+a0)&M,((a2<<1)^target^a1)&M)

def native(dll,value,regs):
    r=Regs(*regs); calls=[]; errors=[]
    @CALL
    def callback(_,target,ret,ptr):
        try:
            q=ptr.contents; args=(q.a0,q.a1,q.a2); calls.append((target,ret,*args))
            q.a0,q.a1,q.a2=effect(target,ret,*args)
        except Exception as exc: errors.append(exc)
    fn=dll.special_selector; fn.argtypes=[U,ctypes.POINTER(Regs),CALL,ctypes.c_void_p]; fn.restype=U
    pc=fn(value,ctypes.byref(r),callback,None)
    if errors: raise errors[0]
    return pc,(r.a0,r.a1,r.a2),calls

class SpecialSelector(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=env.IMAGE.read_bytes()
        if len(data)!=76800 or hashlib.sha256(data).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('image identity')
        if data[0x14812-0x8000:0x14848-0x8000]!=dec.CODE or data[0x14800-0x8000:0x14812-0x8000]!=selector.CODE: raise ValueError('instruction identity')
        cls.tmp=tempfile.TemporaryDirectory(prefix='tsl9-special-'); folder=Path(cls.tmp.name)
        source=(HERE/'special_selector_projection.c').read_text(encoding='utf-8'); variants={'base':source}
        for name,old,new in [('first','r->a0=0u; call(ctx,0x12a6eu','r->a0=1u; call(ctx,0x12a6eu'),('second','r->a0=0u; call(ctx,0x12aa0u,0x1481eu','r->a0=2u; call(ctx,0x12aa0u,0x1481eu'),('last','r->a0=1u; call(ctx,0x12aa0u,0x14824u','r->a0=2u; call(ctx,0x12aa0u,0x14824u'),('tail','r->a2=1u; r->a1=188u','r->a2=2u; r->a1=188u')]:
            if source.count(old)!=1: raise ValueError('mutation anchor '+name)
            variants[name]=source.replace(old,new)
        cls.dlls={}
        for lang,flag in [('c','/TC /std:c11'),('cpp','/TP /std:c++17')]:
            for name,text in variants.items():
                src=folder/(lang+name+'.c'); dll=folder/(lang+name+'.dll'); bat=folder/'build.cmd'; src.write_text(text,encoding='utf-8')
                bat.write_text('@call "'+str(env.VCVARS)+'" >nul\n@if errorlevel 1 exit /b 1\n@cl /nologo /W4 /LD '+flag+' "'+str(src)+'" /Fe:"'+str(dll)+'"\n@exit /b %errorlevel%\n',encoding='utf-8')
                subprocess.run(['cmd.exe','/d','/c',str(bat)],cwd=folder,check=True,stdout=subprocess.DEVNULL)
                cls.dlls[lang,name]=ctypes.CDLL(str(dll))

    @classmethod
    def tearDownClass(cls):
        for dll in cls.dlls.values(): ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(dll._handle))
        cls.dlls.clear()
        for n in range(10):
            try: cls.tmp.cleanup(); break
            except PermissionError:
                if n==9: raise
                time.sleep(.2)

    def test_original_cases_and_callback_effects(self):
        schedules={0:[(0x12a6e,0x14818,0),(0x12aa0,0x1481e,1),(0x12aa0,0x14824,2)],0x1000:[(0x12a6e,0x14834,1),(0x12aa0,0x1481e,0),(0x12aa0,0x14824,2)],0x2000:[(0x12a6e,0x1483e,2),(0x12aa0,0x14844,0),(0x12aa0,0x14824,1)]}
        caught={(lang,name):False for lang in ('c','cpp') for name in ('first','second','last','tail')}
        for value in (0,0x1000,0x2000,1,65535,0xffffffff):
            for i in range(1024):
                regs=((i*0x9e3779b9)&M,(i*0x10001+3)&M,(i*0x10204081+7)&M)
                want=dec.run(dec.CODE,value,*regs,effect)
                if value in schedules:
                    self.assertEqual([(x[0],x[1],x[2]) for x in want[2]],schedules[value])
                    self.assertEqual((want[0],want[1][1:]),(0x1411a,(188,1)))
                else: self.assertEqual(want,(0x14848,regs,[]))
                for lang in ('c','cpp'):
                    self.assertEqual(native(self.dlls[lang,'base'],value,regs),want,(lang,value,i))
                    if i==0:
                        for name in ('first','second','last','tail'):
                            if native(self.dlls[lang,name],value,regs)!=want: caught[lang,name]=True
        self.assertTrue(all(caught.values()),caught)

    def test_selector_composition_all_halfwords(self):
        for v in range(65536):
            pc,got,_=selector.run(selector.CODE,0x1000,{0x1002:v&255,0x1003:v>>8})
            end,_,calls=dec.run(dec.CODE,got,9,8,7,effect)
            if pc==0x14848: self.assertEqual((end,len(calls)),(0x14848,0))
            else: self.assertEqual((end,len(calls)),(0x1411a,3))

    def test_instruction_mutation_and_truncation(self):
        altered=bytearray(dec.CODE); altered[0]=0x05
        self.assertNotEqual(dec.run(bytes(altered),0,0,0,0,effect),dec.run(dec.CODE,0,0,0,0,effect))
        with self.assertRaises(ValueError): dec.run(dec.CODE[:3],0,0,0,0,effect)
        altered=bytearray(dec.CODE); altered[0]=0
        with self.assertRaises(ValueError): dec.run(bytes(altered),0,0,0,0,effect)

if __name__=='__main__': unittest.main()
