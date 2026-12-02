#!/usr/bin/env python3
"""Host C route/header projection compared with pinned local instruction decoders."""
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

image=load('image_header_c','test_iteration.py')
route=load('route_header_c','route_gate_14486.py')
header=load('header_route_c','header_gate_147e4.py')
U=ctypes.c_uint32
class State(ctypes.Structure):
    _fields_=[(name,U) for name in ('s0','s1','s2','sp','a0','a1')]
READ=ctypes.CFUNCTYPE(ctypes.c_uint8,ctypes.c_void_p,U)
CALL=ctypes.CFUNCTYPE(None,ctypes.c_void_p,U,U,ctypes.POINTER(State))


def exercise(dll,command,s0,s1,s2,sp,memory,change):
    mem=dict(memory); events=[]; errors=[]
    state=State(s0,s1,s2,sp,0,0)
    @READ
    def read8(_,addr):
        try:
            value=mem[addr]; events.append(('read',addr,value)); return value
        except Exception as exc: errors.append(exc); return 0
    @CALL
    def call(_,target,ret,ptr):
        try:
            r=ptr.contents
            events.append(('call',target,ret,r.a0,r.a1,r.s0,r.s1,r.s2,r.sp))
            if change and ret==0x147fc:
                r.a0=0xabcdefff; r.a1=0x76543210; r.s0=0x3000; r.s1=0x7777; r.s2=513; r.sp=0xfffffffc
                mem[0x3002]=0x5a
        except Exception as exc: errors.append(exc)
    fn=dll.route_header; fn.argtypes=[U,ctypes.POINTER(State),READ,CALL,ctypes.c_void_p]; fn.restype=U
    pc=fn(command,ctypes.byref(state),read8,call,None)
    if errors: raise errors[0]
    return pc,(state.s0,state.s1,state.s2,state.sp,state.a0,state.a1),mem,events


def expected(command,s0,s1,s2,sp,memory,change):
    pc,r,reads=route.run(route.CODE,command,s0,s2,memory)
    events=[('read',a,v) for a,v in reads]
    state=(s0,s1,s2,sp,0,0)
    if pc!=0x147e4: return pc,state,dict(memory),events
    def callback(call,mem):
        target,ret,a0,a1,x0,x1,x2,xsp=call
        events.append(('call',target,ret,a0,a1,x0,x1,x2,xsp))
        if change and ret==0x147fc:
            mem[0x3002]=0x5a
            return {10:0xabcdefff,11:0x76543210,8:0x3000,9:0x7777,18:513,2:0xfffffffc}
        return {10:a0,11:a1,8:x0,9:x1,18:x2,2:xsp}
    prefix=len(events)
    pc,r,mem,reads,calls=header.run(header.CODE,r[15],s0,s1,s2,sp,memory,callback)
    # Header reads precede the callbacks, which were appended during decoding.
    events[prefix:prefix]=[('read',a,v) for a,v in reads]
    return pc,(r[8],r[9],r[18],r[2],r[10],r[11]),mem,events


class HeaderRouteC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=image.IMAGE.read_bytes()
        if len(data)!=76800 or hashlib.sha256(data).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('image identity')
        if data[0x14486-0x8000:0x14498-0x8000]!=route.CODE or data[0x147e4-0x8000:0x14800-0x8000]!=header.CODE: raise ValueError('instruction identity')
        cls.tmp=tempfile.TemporaryDirectory(prefix='tsl9-route-c-'); folder=Path(cls.tmp.name)
        source=(HERE/'header_route_projection.c').read_text(encoding='utf-8'); variants={'base':source}
        for name,old,new in [('command','command != 192u','command != 193u'),('s2','r->s2 == 1u','r->s2 == 0u'),('first','first != 255u','first != 254u'),('second','!= 255u) return 0x1491au;\n    r->a0','!= 254u) return 0x1491au;\n    r->a0'),('arg','r->a1=2u','r->a1=3u')]:
            if source.count(old)!=1: raise ValueError('mutation anchor '+name)
            variants[name]=source.replace(old,new)
        cls.dlls={}
        for lang,flags in [('c','/TC /std:c11'),('cpp','/TP /std:c++17')]:
            for name,text in variants.items():
                src=folder/(lang+name+'.c'); dll=folder/(lang+name+'.dll'); batch=folder/'build.cmd'
                src.write_text(text,encoding='utf-8')
                batch.write_text('@call "'+str(image.VCVARS)+'" >nul\n@if errorlevel 1 exit /b 1\n@cl /nologo /W4 /LD '+flags+' "'+str(src)+'" /Fe:"'+str(dll)+'"\n@exit /b %errorlevel%\n',encoding='utf-8')
                subprocess.run(['cmd.exe','/d','/c',str(batch)],cwd=folder,check=True,stdout=subprocess.DEVNULL)
                cls.dlls[(lang,name)]=ctypes.CDLL(str(dll))

    @classmethod
    def tearDownClass(cls):
        for dll in cls.dlls.values(): ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(dll._handle))
        cls.dlls.clear()
        for attempt in range(10):
            try: cls.tmp.cleanup(); break
            except PermissionError:
                if attempt==9: raise
                time.sleep(0.2)

    def test_all_header_bytes(self):
        for first in range(256):
            for second in range(256):
                args=(192,0x1000,0x3333,2,0x4000,{0x1000:first,0x1001:second},False)
                want=expected(*args)
                for lang in ('c','cpp'):
                    self.assertEqual(exercise(self.dlls[(lang,'base')],*args),want,(lang,first,second))

    def test_call_changes_wrap_and_negative_controls(self):
        cases=[(192,0x1000,0x3333,2,0x4000,{0x1000:255,0x1001:255},True),
               (192,0xffffffff,1,2,0,{0xffffffff:255,0:255},False),
               (192,0x1000,0x3333,1,0x4000,{0x1000:255},False),
               (191,0x1000,0x3333,2,0x4000,{},False),
               (193,0x1000,0x3333,2,0x4000,{0x1000:255,0x1001:255},False),
               (192,0x1000,0x3333,2,0x4000,{0x1000:254,0x1001:255},False),
               (192,0x1000,0x3333,2,0x4000,{0x1000:255,0x1001:254},False)]
        for lang in ('c','cpp'):
            diffs={x:0 for x in ('command','s2','first','second','arg')}
            for args in cases:
                want=expected(*args)
                self.assertEqual(exercise(self.dlls[(lang,'base')],*args),want)
                for mutant in diffs:
                    try: got=exercise(self.dlls[(lang,mutant)],*args)
                    except KeyError: got='unexpected-read'
                    if got!=want: diffs[mutant]+=1
            self.assertTrue(all(diffs.values()),(lang,diffs))

if __name__=='__main__': unittest.main()
