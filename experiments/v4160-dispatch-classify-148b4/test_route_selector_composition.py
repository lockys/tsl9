#!/usr/bin/env python3
"""Stitch the C route/header and selector/provider/loop projections."""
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

head=load('route_selector_header','test_header_route_c.py')
sel=load('route_selector_selector','test_selector_provider_c.py')
U=ctypes.c_uint32


def expected(command,s0,s1,s2,sp,initial,change,mode,cap):
    pc,state,mem,events=head.expected(command,s0,s1,s2,sp,initial,change)
    events=[(('read8',*event[1:]) if event[0]=='read' else event) for event in events]
    if pc!=0x14800: return pc,state,[0]*8,mem,events,[],[]
    pc,out,mem,more,words,calls=sel.expected(state[0],state[3],state[2],cap,mem,mode)
    return pc,state,out,mem,events+more,words,calls


def execute(dll,command,s0,s1,s2,sp,initial,change,mode,cap):
    mem=dict(initial); events=[]; words=[]; calls=[]; errors=[]
    r=head.State(s0,s1,s2,sp,0,0)
    @head.READ
    def read8(_,a):
        try: v=mem[a]; events.append(('read8',a,v)); return v
        except Exception as exc: errors.append(exc); return 0
    @head.CALL
    def direct(_,target,ret,ptr):
        try:
            x=ptr.contents
            events.append(('call',target,ret,x.a0,x.a1,x.s0,x.s1,x.s2,x.sp))
            if change and ret==0x147fc:
                x.a0=0xabcdefff; x.a1=0x76543210; x.s0=0x3000; x.s1=0x7777; x.s2=513; x.sp=0xfffffffc
                mem[0x3002]=0x5a
        except Exception as exc: errors.append(exc)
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
    out=(U*8)(); fn=dll.route_selector
    fn.argtypes=[U,ctypes.POINTER(head.State),U,head.READ,sel.READ16,sel.WRITE16,sel.READ32,head.CALL,sel.PROVIDER,ctypes.c_void_p,ctypes.POINTER(U)]; fn.restype=U
    pc=fn(command,ctypes.byref(r),cap,read8,read16,write16,read32,direct,provider,None,out)
    if errors: raise errors[0]
    return pc,(r.s0,r.s1,r.s2,r.sp,r.a0,r.a1),list(out),mem,events,words,calls


class RouteSelectorComposition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        image=head.image.IMAGE.read_bytes()
        if len(image)!=76800 or hashlib.sha256(image).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('image identity')
        for addr,code in ((0x14486,head.route.CODE),(0x147e4,head.header.CODE),(0x14800,sel.selector.CODE),(0x14848,sel.three.CODE),(0x1486a,sel.three.prefix.CODE),(0x1488e,sel.shared.GATE),(0x148b4,bytes.fromhex(sel.base.CODE))):
            if image[addr-0x8000:addr-0x8000+len(code)]!=code: raise ValueError('instruction identity')
        cls.tmp=tempfile.TemporaryDirectory(prefix='tsl9-route-selector-'); folder=Path(cls.tmp.name)
        text=(HERE/'route_selector_composition.c').read_text(encoding='utf-8')
        variants={'base':text}
        for name,old,new in [('s0','selector_provider(after_header->s0,','selector_provider(after_header->s1,'),('sp','after_header->sp,after_header->s2,','after_header->sp+2u,after_header->s2,'),('s2','after_header->sp,after_header->s2,','after_header->sp,after_header->s2+2u,'),('gate','if (pc!=0x14800u)','if (pc==0x14800u)')]:
            if text.count(old)!=1: raise ValueError('mutation anchor '+name)
            variants[name]=text.replace(old,new)
        cls.dlls={}
        others=[HERE/'header_route_projection.c',HERE/'selector_provider_projection.c',HERE/'loop_projection.c']
        for lang,flag in [('c','/TC /std:c11'),('cpp','/TP /std:c++17')]:
            for name,source in variants.items():
                src=folder/(lang+name+'.c'); dll=folder/(lang+name+'.dll'); bat=folder/'build.cmd'; src.write_text(source,encoding='utf-8')
                inputs=' '.join('"'+str(path)+'"' for path in [src,*others])
                bat.write_text('@call "'+str(head.image.VCVARS)+'" >nul\n@if errorlevel 1 exit /b 1\n@cl /nologo /W4 /LD '+flag+' '+inputs+' /Fe:"'+str(dll)+'"\n@exit /b %errorlevel%\n',encoding='utf-8')
                subprocess.run(['cmd.exe','/d','/c',str(bat)],cwd=folder,check=True,stdout=subprocess.DEVNULL)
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

    def test_decoded_path_and_mutants(self):
        cases=[]
        for command,first,second,value,length,change,mode in [(191,255,255,1,6,False,'noop'),(192,255,255,1,1,False,'noop'),(192,254,255,1,6,False,'noop'),(192,255,254,1,6,False,'noop'),(192,255,255,0,6,False,'noop'),(192,255,255,4096,6,False,'noop'),(192,255,255,8192,6,False,'noop'),(192,255,255,1,6,False,'noop'),(192,255,255,1,514,False,'clobber'),(192,255,255,1,6,False,'registers'),(192,255,255,1,6,True,'noop')]:
            s0=0x1000; s1=0x5000; sp=0x2000; mem={s0:first,s0+1:second}; sel.three.put32(mem,0x40048,0x12345); sel.three.put32(mem,0x50048,0x3333)
            for i in range(1,8):
                sel.shared.put16(mem,s0+2*i,0x1000+i)
                sel.shared.put16(mem,0x3000+2*i,0x2000+i)
                sel.shared.put16(mem,s1+2*i,0x3000+i)
            sel.shared.put16(mem,s0+2,value)
            cases.append((command,s0,s1,length,sp,mem,change,mode,3))
        # Provider destination equals the first source halfword after selector.
        s0=0x202e; sp=0x2000; mem={s0:255,s0+1:255}
        sel.three.put32(mem,0x40048,0x12345)
        for i in range(1,8): sel.shared.put16(mem,s0+2*i,0x1000+i)
        cases.append((192,s0,0x5000,6,sp,mem,False,'fill',3))
        changed=expected(*cases[-2])
        self.assertEqual(changed[1],(0x3000,0x7777,513,0xfffffffc,0xabcdefff,0x76543210))
        self.assertEqual((changed[0],changed[2][:2]),(0x1488e,[0x205a,255]))
        alias=expected(*cases[-1])
        self.assertEqual((alias[0],alias[2][:2]),(0x14892,[0x1001,2]))
        self.assertEqual([x[2] for x in alias[4] if x[0]=='read16'],[0x1001,0,0])
        for lang in ('c','cpp'):
            caught={name:False for name in ('s0','sp','s2','gate')}
            for args in cases:
                want=expected(*args)
                self.assertEqual(execute(self.dlls[lang,'base'],*args),want,(lang,args[:5],args[-3:]))
                for name in caught:
                    try: got=execute(self.dlls[lang,name],*args)
                    except KeyError: got='unexpected read'
                    if got!=want: caught[name]=True
            self.assertTrue(all(caught.values()),(lang,caught))

if __name__=='__main__': unittest.main()
