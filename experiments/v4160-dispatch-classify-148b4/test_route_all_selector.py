#!/usr/bin/env python3
"""Route/header through every selector path with explicit a2 callbacks."""
import ctypes, hashlib, importlib.util, subprocess, tempfile, time, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent

def load(name,file):
    spec=importlib.util.spec_from_file_location(name,HERE/file); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
allp=load('route_all_env','test_all_selector_projection.py')
head=load('route_all_head','test_header_route_c.py')
sel=allp.sel; special=allp.spec; U=ctypes.c_uint32
class State(ctypes.Structure): _fields_=[(name,U) for name in ('s0','s1','s2','sp','a0','a1','a2')]
DIRECT=ctypes.CFUNCTYPE(None,ctypes.c_void_p,U,U,ctypes.POINTER(State))

def changed(ret,mem,vals,mode):
    s0,s1,s2,sp,a0,a1,a2=vals
    if mode and ret==0x147fc: a2=0x7777
    if mode and ret==0x14800:
        a0=0x1234; a1=0x5678; a2=0x8888
        if mode=='selector': sel.shared.put16(mem,s0+2,0x2000)
        if mode=='rebase':
            s0=0x3000; sp=0xfffffffc; s2=6
            sel.shared.put16(mem,s0+2,0x1000)
    return s0,s1,s2,sp,a0,a1,a2

def expected(command,s0,s1,s2,sp,a2,initial,mode,cap):
    pc,route,reads=head.route.run(head.route.CODE,command,s0,s2,initial)
    events=[('read8',a,v) for a,v in reads]; state=(s0,s1,s2,sp,0,0,a2); mem=dict(initial)
    reg=(0x11,0x22,0x33)
    if pc==0x147e4:
        def call(row,mem):
            target,ret,a0,a1,x0,x1,x2,xsp,x12=row
            events.append(('call',target,ret,a0,a1,x0,x1,x2,xsp,x12))
            s0_,s1_,s2_,sp_,a0_,a1_,a2_=changed(ret,mem,(x0,x1,x2,xsp,a0,a1,x12),mode)
            return {8:s0_,9:s1_,18:s2_,2:sp_,10:a0_,11:a1_,12:a2_}
        prefix=len(events)
        pc,r,mem,reads,_=head.header.run(head.header.CODE,route[15],s0,s1,s2,sp,mem,call,a2=a2)
        events[prefix:prefix]=[('read8',a,v) for a,v in reads]
        state=(r[8],r[9],r[18],r[2],r[10],r[11],r[12])
    if pc!=0x14800: return pc,state,reg,[0]*8,mem,events,[],[],[]
    pc,reg,out,mem,more,words,calls,specials=allp.expected(state[0],state[3],state[2],cap,state[4:],mem,'noop')
    return pc,state,reg,out,mem,events+more,words,calls,specials

def execute(dll,command,s0,s1,s2,sp,a2,initial,mode,cap):
    mem=dict(initial); events=[]; words=[]; calls=[]; specials=[]; errors=[]
    state=State(s0,s1,s2,sp,0,0,a2); regs=special.Regs(0x11,0x22,0x33)
    @head.READ
    def read8(_,addr):
        try: v=mem[addr]; events.append(('read8',addr,v)); return v
        except Exception as e: errors.append(e); return 0
    @DIRECT
    def direct(_,target,ret,p):
        try:
            r=p.contents; events.append(('call',target,ret,r.a0,r.a1,r.s0,r.s1,r.s2,r.sp,r.a2))
            vals=changed(ret,mem,(r.s0,r.s1,r.s2,r.sp,r.a0,r.a1,r.a2),mode)
            r.s0,r.s1,r.s2,r.sp,r.a0,r.a1,r.a2=vals
        except Exception as e: errors.append(e)
    @sel.READ16
    def read16(_,a):
        try: v=sel.shared.get16(mem,a); events.append(('read16',a,v)); return v
        except Exception as e: errors.append(e); return 0
    @sel.WRITE16
    def write16(_,a,v):
        try: sel.shared.put16(mem,a,v); events.append(('write16',a,v))
        except Exception as e: errors.append(e)
    @sel.READ32
    def read32(_,a):
        try: v=sel.three.get32(mem,a); words.append((a,v)); return v
        except Exception as e: errors.append(e); return 0
    @sel.PROVIDER
    def provider(_,target,ret,dest,val,count,p2,p3):
        try:
            args=(dest,val,count); calls.append((target,ret,*args,p2[0],p3[0]))
            p2[0],p3[0]=sel.effect(target,ret,args,p2[0],p3[0],mem,'noop')
        except Exception as e: errors.append(e)
    @special.CALL
    def sc(_,target,ret,p):
        try:
            r=p.contents; args=(r.a0,r.a1,r.a2); specials.append((target,ret,*args))
            r.a0,r.a1,r.a2=special.effect(target,ret,*args)
        except Exception as e: errors.append(e)
    out=(U*8)(); fn=dll.route_all_selector
    fn.argtypes=[U,ctypes.POINTER(State),ctypes.POINTER(special.Regs),U,head.READ,sel.READ16,sel.WRITE16,sel.READ32,DIRECT,special.CALL,sel.PROVIDER,ctypes.c_void_p,ctypes.POINTER(U)]; fn.restype=U
    pc=fn(command,ctypes.byref(state),ctypes.byref(regs),cap,read8,read16,write16,read32,direct,sc,provider,None,out)
    if errors: raise errors[0]
    return pc,(state.s0,state.s1,state.s2,state.sp,state.a0,state.a1,state.a2),(regs.a0,regs.a1,regs.a2),list(out),mem,events,words,calls,specials

class RouteAll(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=head.image.IMAGE.read_bytes()
        if len(data)!=76800 or hashlib.sha256(data).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('image identity')
        for addr,code in ((0x14486,head.route.CODE),(0x147e4,head.header.CODE),(0x14800,sel.selector.CODE),(0x14812,special.dec.CODE),(0x14848,sel.three.CODE),(0x1486a,sel.three.prefix.CODE),(0x1488e,sel.shared.GATE),(0x148b4,bytes.fromhex(sel.base.CODE))):
            if data[addr-0x8000:addr-0x8000+len(code)]!=code: raise ValueError('instruction identity')
        cls.tmp=tempfile.TemporaryDirectory(prefix='tsl9-route-all-'); folder=Path(cls.tmp.name); text=(HERE/'route_all_selector.c').read_text(encoding='utf8'); variants={'base':text}
        for name,old,new in [('a2','special_regs->a2=r->a2','special_regs->a2=0u'),('order','direct(ctx,0x13ba6u,0x147fcu,r);\n    direct(ctx,0x1070au,0x14800u,r);','direct(ctx,0x1070au,0x14800u,r);\n    direct(ctx,0x13ba6u,0x147fcu,r);'),('gate','command!=192u','command!=193u')]:
            if text.count(old)!=1: raise ValueError('mutation anchor '+name)
            variants[name]=text.replace(old,new)
        cls.dlls={}; others=[HERE/'all_selector_projection.c',HERE/'special_selector_projection.c',HERE/'selector_provider_projection.c',HERE/'loop_projection.c']
        for lang,flag in [('c','/TC /std:c11'),('cpp','/TP /std:c++17')]:
            for name,source in variants.items():
                src=folder/(lang+name+'.c'); dll=folder/(lang+name+'.dll'); bat=folder/'build.cmd'; src.write_text(source,encoding='utf8')
                inputs=' '.join('"'+str(p)+'"' for p in [src,*others]); bat.write_text('@call "'+str(head.image.VCVARS)+'" >nul\n@if errorlevel 1 exit /b 1\n@cl /nologo /W4 /LD '+flag+' '+inputs+' /Fe:"'+str(dll)+'"\n@exit /b %errorlevel%\n',encoding='utf8')
                subprocess.run(['cmd.exe','/d','/c',str(bat)],cwd=folder,check=True,stdout=subprocess.DEVNULL); cls.dlls[lang,name]=ctypes.CDLL(str(dll))
    @classmethod
    def tearDownClass(cls):
        for dll in cls.dlls.values(): ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(dll._handle))
        cls.dlls.clear()
        for attempt in range(10):
            try: cls.tmp.cleanup(); break
            except PermissionError:
                if attempt==9: raise
                time.sleep(.2)
    def test_paths_and_mutants(self):
        cases=[]
        for command,first,second,value,length,mode in [(191,255,255,1,6,''),(192,255,255,1,1,''),(192,254,255,1,6,''),(192,255,254,1,6,''),(192,255,255,0,6,'change'),(192,255,255,0x1000,6,'change'),(192,255,255,0x2000,6,'change'),(192,255,255,1,6,'change'),(192,255,255,1,6,'selector'),(192,255,255,1,6,'rebase')]:
            s0=0x1000; mem={s0:first,s0+1:second}; sel.three.put32(mem,0x40048,0x12345)
            for i in range(1,9): sel.shared.put16(mem,s0+2*i,0x1100+i)
            sel.shared.put16(mem,s0+2,value); cases.append((command,s0,0x5000,length,0x2000,0x4242,mem,mode,3))
        for lang in ('c','cpp'):
            caught={name:False for name in ('a2','order','gate')}
            for args in cases:
                want=expected(*args); self.assertEqual(execute(self.dlls[lang,'base'],*args),want,(lang,args[:6],args[-2]))
                for name in caught:
                    try: got=execute(self.dlls[lang,name],*args)
                    except KeyError: got='unexpected read'
                    if got!=want: caught[name]=True
            self.assertTrue(all(caught.values()),(lang,caught))
        result=expected(*cases[4]); self.assertEqual(result[1][-1],0x8888); self.assertEqual(result[-1][0][-1],0x8888)
        self.assertEqual(expected(*cases[-2])[0],0x1411a)
        rebased=expected(*cases[-1]); self.assertEqual(rebased[1][:4],(0x3000,0x5000,6,0xfffffffc))
        self.assertEqual(rebased[4][0x3003],0x10); self.assertEqual(rebased[0],0x1411a)

    def test_extended_callback_contract(self):
        mem={0x1001:255}
        with self.assertRaisesRegex(ValueError,'callback register set'):
            head.header.run(head.header.CODE,255,0x1000,0x5000,6,0x2000,mem,
                lambda call,ram:{8:0,9:0,18:0,2:0,10:0,11:0},a2=0x4242)

if __name__=='__main__': unittest.main()
