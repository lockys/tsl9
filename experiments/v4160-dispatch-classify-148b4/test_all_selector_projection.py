#!/usr/bin/env python3
"""Compare combined C selector paths with pinned finite instruction decoders."""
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
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
sel=load('all_selector_env','test_selector_provider_c.py')
spec=load('all_selector_special','test_special_selector.py')
U=ctypes.c_uint32


def expected(s0,sp,s2,cap,regs,initial,mode):
    pc,value,reads=sel.selector.run(sel.selector.CODE,s0,initial)
    if pc==0x14848:
        end,out,mem,events,words,calls=sel.expected(s0,sp,s2,cap,initial,mode)
        return end,regs,out,mem,events,words,calls,[]
    end,result,calls=spec.dec.run(spec.dec.CODE,value,*regs,spec.effect)
    return end,result,[value,0,0,0,0,0,0,0],dict(initial),[('read16',a,v) for a,v in reads],[],[],calls


def execute(dll,s0,sp,s2,cap,regs,initial,mode):
    r=spec.Regs(*regs); mem=dict(initial); events=[]; words=[]; calls=[]; specials=[]; errors=[]
    @sel.READ16
    def read16(_,a):
        try: v=sel.shared.get16(mem,a); events.append(('read16',a,v)); return v
        except Exception as exc: errors.append(exc); return 0
    @sel.WRITE16
    def write16(_,a,v):
        try: sel.shared.put16(mem,a,v); events.append(('write16',a,v))
        except Exception as exc: errors.append(exc)
    @sel.READ32
    def read32(_,a):
        try: v=sel.three.get32(mem,a); words.append((a,v)); return v
        except Exception as exc: errors.append(exc); return 0
    @sel.PROVIDER
    def provider(_,target,ret,dest,val,count,p2,p3):
        try:
            args=(dest,val,count); calls.append((target,ret,*args,p2[0],p3[0]))
            a,b=sel.effect(target,ret,args,p2[0],p3[0],mem,mode); p2[0]=a; p3[0]=b
        except Exception as exc: errors.append(exc)
    @spec.CALL
    def special(_,target,ret,p):
        try:
            q=p.contents; args=(q.a0,q.a1,q.a2); specials.append((target,ret,*args))
            q.a0,q.a1,q.a2=spec.effect(target,ret,*args)
        except Exception as exc: errors.append(exc)
    out=(U*8)(); fn=dll.all_selector
    fn.argtypes=[U,U,U,U,ctypes.POINTER(spec.Regs),sel.READ16,sel.WRITE16,sel.READ32,spec.CALL,sel.PROVIDER,ctypes.c_void_p,ctypes.POINTER(U)]; fn.restype=U
    pc=fn(s0,sp,s2,cap,ctypes.byref(r),read16,write16,read32,special,provider,None,out)
    if errors: raise errors[0]
    return pc,(r.a0,r.a1,r.a2),list(out),mem,events,words,calls,specials

class AllSelector(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=sel.base.IMAGE.read_bytes()
        if len(data)!=76800 or hashlib.sha256(data).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('image identity')
        for addr,code in ((0x14800,sel.selector.CODE),(0x14812,spec.dec.CODE),(0x14848,sel.three.CODE),(0x1486a,sel.three.prefix.CODE),(0x1488e,sel.shared.GATE),(0x148b4,bytes.fromhex(sel.base.CODE))):
            if data[addr-0x8000:addr-0x8000+len(code)]!=code: raise ValueError('instruction identity')
        cls.tmp=tempfile.TemporaryDirectory(prefix='tsl9-all-selector-'); folder=Path(cls.tmp.name)
        source=(HERE/'all_selector_projection.c').read_text(encoding='utf-8'); variants={'base':source}
        for name,old,new in [('special','value==0x2000u','value==0x2001u'),('offset','read16(ctx,s0+2u)','read16(ctx,s0+4u)'),('duplicate','return selector_provider_after_read(value,s0','(void)read16(ctx,s0+2u);\n    return selector_provider_after_read(value,s0')]:
            if source.count(old)!=1: raise ValueError('mutation anchor '+name)
            variants[name]=source.replace(old,new)
        cls.dlls={}; others=[HERE/'special_selector_projection.c',HERE/'selector_provider_projection.c',HERE/'loop_projection.c']
        for lang,flag in [('c','/TC /std:c11'),('cpp','/TP /std:c++17')]:
            for name,text in variants.items():
                src=folder/(lang+name+'.c'); dll=folder/(lang+name+'.dll'); bat=folder/'build.cmd'; src.write_text(text,encoding='utf-8')
                inputs=' '.join('"'+str(p)+'"' for p in [src,*others])
                bat.write_text('@call "'+str(sel.base.VCVARS)+'" >nul\n@if errorlevel 1 exit /b 1\n@cl /nologo /W4 /LD '+flag+' '+inputs+' /Fe:"'+str(dll)+'"\n@exit /b %errorlevel%\n',encoding='utf-8')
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

    def test_all_paths_and_one_read(self):
        cases=[]
        for value,s2,mode in [(0,6,'noop'),(0x1000,6,'noop'),(0x2000,6,'noop'),(1,6,'noop'),(0x2001,514,'clobber'),(1,6,'registers'),(1,6,'fill')]:
            s0=0x2000; sp=0x2000-46 if mode=='fill' else 0x3000; mem={}; sel.three.put32(mem,0x40048,0x12345); sel.three.put32(mem,0x50048,0x3333)
            for i in range(1,10): sel.shared.put16(mem,s0+2*i,0x1000+i)
            sel.shared.put16(mem,s0+2,value)
            cases.append((s0,sp,s2,3,(0x55,0x6677,0x8899),mem,mode))
        for lang in ('c','cpp'):
            caught={name:False for name in ('special','offset','duplicate')}
            for args in cases:
                want=expected(*args)
                self.assertEqual(execute(self.dlls[lang,'base'],*args),want,(lang,args[:5],args[-1]))
                for name in caught:
                    try: got=execute(self.dlls[lang,name],*args)
                    except KeyError: got='unexpected read'
                    if got!=want: caught[name]=True
            self.assertTrue(all(caught.values()),(lang,caught))
        # A special-case provider return becomes final a0; do not confuse it
        # with the literal argument of the last call.
        special=expected(*cases[0]); self.assertNotEqual(special[1][0],special[7][-1][2])

if __name__=='__main__': unittest.main()
