#!/usr/bin/env python3
"""Special selector + both wrapper paths in shared synthetic memory.

No actual provider runs. Tail targets are injected and sp/ra must return intact;
a corrupted saved return address aborts the composition rather than pretending
the selector continued normally.
"""
import ctypes, importlib.util, subprocess, tempfile, time, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
w6=load('w6',HERE/'test_projection.py'); w0=w6.prev
special=load('special',HERE.parent/'v4160-dispatch-classify-148b4'/'test_special_selector.py')
M=0xffffffff; U=ctypes.c_uint32

class LostReturn(Exception): pass

def chain(value,regs,sp,mode6,mode0,wrapper6,wrapper0,selector):
    mem={}; transcript=[]
    def boundary(target,ret,a0,a1,a2):
        nonlocal mem
        transcript.append(('selector_call',target,ret,a0,a1,a2))
        if target==0x12a6e:
            result,mem,events=wrapper6(w6.CODE,sp,ret,a0,mem,mode6)
            for event in events: transcript.append(('12a6e',)+event)
            pc,newsp,ra,out_a0=result
            if (pc,newsp,ra)!=(ret,sp,ret): raise LostReturn(('12a6e',result,ret))
        elif target==0x12aa0:
            result,mem,events=wrapper0(w0.CODE,sp,ret,a0,mem,mode0)
            for event in events: transcript.append(('12aa0',)+event)
            pc,newsp,ra,out_a0=result
            if (newsp,ra)!=(sp,ret): raise LostReturn(('12aa0',result,ret))
            if pc not in (0x129c4,0x16dac): raise ValueError('unexpected tail target')
            transcript.append(('tail_target',pc,newsp,ra,out_a0))
            # Explicit injected effect at target, followed by a normal return.
            out_a0=(out_a0+pc+0x234)&M
        else: raise ValueError('unexpected wrapper')
        # a1/a2 are caller-saved; choose explicit synthetic returned values.
        return (out_a0,(a1+target+a0)&M,(a2^ret^a1)&M)
    pc,final,calls=selector(value,regs,boundary)
    return pc,final,calls,mem,transcript

def decoded6(code,*args): return w6.decode(code,*args)
def decoded0(code,*args): return w0.decode(code,*args)
def decoded_selector(value,regs,callback): return special.dec.run(special.dec.CODE,value,*regs,callback)

def native_selector(dll):
    def run(value,regs,callback):
        r=special.Regs(*regs); calls=[]; errors=[]
        @special.CALL
        def cb(_,target,ret,ptr):
            if errors: return
            try:
                q=ptr.contents; args=(q.a0,q.a1,q.a2); calls.append((target,ret,*args))
                q.a0,q.a1,q.a2=callback(target,ret,*args)
            except Exception as e: errors.append(e)
        fn=dll.special_selector; fn.argtypes=[U,ctypes.POINTER(special.Regs),special.CALL,ctypes.c_void_p]; fn.restype=U
        pc=fn(value,ctypes.byref(r),cb,None)
        if errors: raise errors[0]
        return pc,(r.a0,r.a1,r.a2),calls
    return run

def native6(dll): return lambda code,*args:w6.execute(dll,*args)
def native0(dll): return lambda code,*args:w0.execute(dll,*args)

class Composition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        image=w6.build.IMAGE.read_bytes(); w6.verify(image); w0.verify(image)
        if image[0x14812-0x8000:0x14848-0x8000]!=special.dec.CODE: raise ValueError('selector instruction identity')
        cls.tmp=tempfile.TemporaryDirectory(prefix='tsl9-wrapper-composition-'); folder=Path(cls.tmp.name); cls.dlls={}
        sources={'w6':HERE/'projection.c','w0':HERE.parent/'v4160-call-wrapper-12aa0'/'projection.c','selector':HERE.parent/'v4160-dispatch-classify-148b4'/'special_selector_projection.c'}
        for lang,flag in [('c','/TC /std:c11'),('cpp','/TP /std:c++17')]:
            for name,source in sources.items():
                dst=folder/(lang+name+'.c'); dst.write_text(source.read_text(encoding='utf8'),encoding='utf8'); dll=folder/(lang+name+'.dll'); bat=folder/'build.cmd'
                bat.write_text('@call "'+str(w6.build.VCVARS)+'" >nul\n@if errorlevel 1 exit /b 1\n@cl /nologo /W4 /LD '+flag+' "'+str(dst)+'" /Fe:"'+str(dll)+'"\n@exit /b %errorlevel%\n',encoding='utf8')
                subprocess.run(['cmd.exe','/d','/c',str(bat)],cwd=folder,check=True,stdout=subprocess.DEVNULL); cls.dlls[lang,name]=ctypes.CDLL(str(dll))
    @classmethod
    def tearDownClass(cls):
        for dll in cls.dlls.values(): ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(dll._handle))
        cls.dlls.clear()
        for n in range(10):
            try: cls.tmp.cleanup(); break
            except PermissionError:
                if n==9: raise
                time.sleep(.2)
    def test_three_paths_and_shared_stack(self):
        for value in (0,0x1000,0x2000):
            for sp in (0x20010000,0,0x10,0xffffffff):
                for mode6 in ('none','force_zero','force_nonzero'):
                    for mode0 in ('none','zero','nonzero'):
                        args=(value,(0x1234,0xffffffff,0x5678),sp,mode6,mode0)
                        expected=chain(*args,decoded6,decoded0,decoded_selector)
                        self.assertEqual(expected[0],0x1411a); self.assertEqual(expected[1][1:],(188,1))
                        for lang in ('c','cpp'):
                            got=chain(*args,native6(self.dlls[lang,'w6']),native0(self.dlls[lang,'w0']),native_selector(self.dlls[lang,'selector']))
                            self.assertEqual(got,expected,(lang,args))
        # On selector 0 the first wrapper's 20-byte object ends at entry sp-17.
        # Later wrapper saves its own argument at sp-20, overwriting the final
        # word of that now-dead object. This is an address-level witness only.
        sp=0x20010000
        _,_,_,mem,events=chain(0,(0,0,0),sp,'none','none',decoded6,decoded0,decoded_selector)
        self.assertIn(('12a6e','write',sp-20,1,4),events)
        self.assertIn(('12aa0','write',sp-20,2),events)
        self.assertEqual(w0.get(mem,sp-20),2)
    def test_corrupt_return_stops_chain(self):
        with self.assertRaises(LostReturn): chain(0,(0,0,0),0x20010000,'both','none',decoded6,decoded0,decoded_selector)
        with self.assertRaises(LostReturn): chain(0,(0,0,0),0x20010000,'none','both',decoded6,decoded0,decoded_selector)
        # Native callback exceptions cannot unwind through ctypes, but the
        # harness surfaces the recorded error after selector returns.
        for lang in ('c','cpp'):
            with self.assertRaises(LostReturn):
                chain(0,(0,0,0),0x20010000,'both','none',native6(self.dlls[lang,'w6']),native0(self.dlls[lang,'w0']),native_selector(self.dlls[lang,'selector']))

if __name__=='__main__': unittest.main()
