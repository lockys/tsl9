#!/usr/bin/env python3
"""0x1070a original-instruction projection and host C/C++ differential."""
import ctypes, hashlib, importlib.util, subprocess, tempfile, time, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('w0',HERE.parent/'v4160-call-wrapper-12aa0'/'test_projection.py')
w=importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
U=ctypes.c_uint32; M=0xffffffff; START=0x1070a
CODE=bytes.fromhex('411106c6eff05f920145eff09ff0b7070400bc473146814517c5ff1f130565898297ef904fbc1795ffff13056540ef809f97b240170500001305250841016f809f96')
class Regs(ctypes.Structure): _fields_=[(x,U) for x in ('a0','a1','a2')]
class Result(ctypes.Structure): _fields_=[(x,U) for x in ('pc','sp','ra','a0','a1','a2')]
READ=ctypes.CFUNCTYPE(U,ctypes.c_void_p,U)
WRITE=ctypes.CFUNCTYPE(None,ctypes.c_void_p,U,U)
CALL=ctypes.CFUNCTYPE(None,ctypes.c_void_p,U,U,U,ctypes.POINTER(Regs))

def verify(image):
    if len(image)!=76800 or hashlib.sha256(image).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('BIN identity')
    verify_code(image[START-0x8000:START-0x8000+len(CODE)])
def verify_code(code):
    if code!=CODE: raise ValueError('instruction identity')

def effect(mem,target,ret,sp,regs,mode):
    if ret==0x10718 and mode in ('slot','both'): w.put(mem,0x40048,0x12345)
    if ret==0x10730 and mode in ('saved_ra','both'): w.put(mem,(sp+12)&M,0xabcdef13)
    a0,a1,a2=regs
    return ((a0+target+3)&M,(a1+ret+a0)&M,(a2^target^a1)&M)

def decode(code,sp,ra,regs,initial,mode,effect_fn=effect):
    mem=dict(initial); events=[]; pc=START; a0,a1,a2=regs; a5=0
    def rd(addr):
        addr &= M; value=w.get(mem,addr); events.append(('read',addr,value)); return value
    def wr(addr,value):
        addr &= M; w.put(mem,addr,value); events.append(('write',addr,value))
    def call(target,ret):
        nonlocal a0,a1,a2,ra
        events.append(('call',target,ret,sp,a0,a1,a2)); a0,a1,a2=effect_fn(mem,target,ret,sp,(a0,a1,a2),mode); ra=ret
    for _ in range(40):
        off=pc-START
        if off<0 or off+2>len(code): raise ValueError('instruction outside window')
        h=int.from_bytes(code[off:off+2],'little')
        if h==0x1141: sp=(sp-16)&M; pc+=2
        elif h==0xc606: wr(sp+12,ra); pc+=2
        elif h==0x4501: a0=0; pc+=2
        elif h==0x47bc: a5=rd((a5+72)&M); pc+=2
        elif h==0x4631: a2=12; pc+=2
        elif h==0x4581: a1=0; pc+=2
        elif h==0x9782: target=a5&~1; call(target,pc+2); pc+=2
        elif h==0x40b2: ra=rd(sp+12); pc+=2
        elif h==0x0141: sp=(sp+16)&M; pc+=2
        elif h&3==3:
            if off+4>len(code): raise ValueError('truncated instruction')
            word=int.from_bytes(code[off:off+4],'little'); op=word&127; rd_num=(word>>7)&31
            if op==0x37 and rd_num==15: a5=word&0xfffff000; pc+=4
            elif op==0x17 and rd_num==10: a0=(pc+(word&0xfffff000))&M; pc+=4
            elif op==0x13 and rd_num==10 and (word>>15)&31==10 and (word>>12)&7==0: a0=(a0+w.sign(word>>20,12))&M; pc+=4
            elif op==0x6f and rd_num in (0,1):
                imm=((word>>31)&1)<<20 | ((word>>12)&255)<<12 | ((word>>20)&1)<<11 | ((word>>21)&1023)<<1
                target=(pc+w.sign(imm,21))&M
                if rd_num==0: return (target,sp,ra,a0,a1,a2),mem,events
                if (pc,target) not in ((0x1070e,0x10032),(0x10714,0x1061c),(0x1072c,0x9af0),(0x10738,0x90b0)): raise ValueError('unexpected call')
                call(target,pc+4); pc+=4
            else: raise ValueError('unsupported word')
        else: raise ValueError('unsupported compressed instruction')
    raise ValueError('instruction limit')

def execute(dll,sp,ra,regs,initial,mode,effect_fn=effect):
    mem=dict(initial); events=[]; errors=[]
    @READ
    def read(_,addr):
        try: value=w.get(mem,addr); events.append(('read',addr,value)); return value
        except Exception as e: errors.append(e); return 0
    @WRITE
    def write(_,addr,value):
        try: w.put(mem,addr,value); events.append(('write',addr,value))
        except Exception as e: errors.append(e)
    @CALL
    def call(_,target,ret,callsp,ptr):
        try:
            r=ptr.contents; v=(r.a0,r.a1,r.a2); events.append(('call',target,ret,callsp,*v)); r.a0,r.a1,r.a2=effect_fn(mem,target,ret,callsp,v,mode)
        except Exception as e: errors.append(e)
    r=Regs(*regs); out=Result(); fn=dll.wrapper_1070a
    fn.argtypes=[U,U,ctypes.POINTER(Regs),READ,WRITE,CALL,ctypes.c_void_p,ctypes.POINTER(Result)]; fn.restype=None
    fn(sp,ra,ctypes.byref(r),read,write,call,None,ctypes.byref(out))
    if errors: raise errors[0]
    return (out.pc,out.sp,out.ra,out.a0,out.a1,out.a2),mem,events

class Wrapper(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        verify(w.build.IMAGE.read_bytes()); cls.tmp=tempfile.TemporaryDirectory(prefix='tsl9-wrapper-1070a-'); folder=Path(cls.tmp.name)
        text=(HERE/'projection.c').read_text(encoding='utf8'); variants={'base':text}
        for name,old,new in [('slot','0x40048u','0x4004cu'),('indirect','target=read32(ctx,0x40048u)&~1u;','target=read32(ctx,0x40048u);'),('length','r->a2=12u;','r->a2=13u;'),('tail','out->pc=0x90b0u;','out->pc=0x90b2u;'),('ra','ra=read32(ctx,sp+12u);','/* incorrectly preserve initial ra */')]:
            if text.count(old)!=1: raise ValueError('mutation anchor '+name)
            variants[name]=text.replace(old,new)
        cls.dlls={}
        for lang,flag in [('c','/TC /std:c11'),('cpp','/TP /std:c++17')]:
            for name,source in variants.items():
                src=folder/(lang+name+'.c'); dll=folder/(lang+name+'.dll'); bat=folder/'build.cmd'; src.write_text(source,encoding='utf8')
                bat.write_text('@call "'+str(w.build.VCVARS)+'" >nul\n@if errorlevel 1 exit /b 1\n@cl /nologo /W4 /LD '+flag+' "'+str(src)+'" /Fe:"'+str(dll)+'"\n@exit /b %errorlevel%\n',encoding='utf8')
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
    def test_original_projection(self):
        for lang in ('c','cpp'):
            caught={name:False for name in ('slot','indirect','length','tail','ra')}
            for sp in (0x20010000,0,0x4004c,0xffffffff):
                for raw in (0,0x12345,0xffffffff):
                    for mode in ('none','slot','saved_ra','both'):
                        initial={}; w.put(initial,0x40048,raw); w.put(initial,0x4004c,0x20001)
                        args=(sp,0x12345679,(17,23,29),initial,mode); expected=decode(CODE,*args)
                        self.assertEqual(execute(self.dlls[lang,'base'],*args),expected,(lang,args))
                        for name in caught:
                            if execute(self.dlls[lang,name],*args)!=expected: caught[name]=True
            self.assertTrue(all(caught.values()),(lang,caught))
        initial={}; w.put(initial,0x40048,0x12345)
        result,_,events=decode(CODE,0x20010000,0x12345679,(17,23,29),initial,'none')
        calls=[e for e in events if e[0]=='call']
        self.assertEqual([x[1] for x in calls],[0x10032,0x1061c,0x12344,0x9af0,0x90b0])
        self.assertEqual(calls[2][4:7],(0x2000bfb8,0,12))
        self.assertEqual((result[0],result[3]),(0x90b0,0x107c0))
        # A saved return slot may alias the function-pointer slot in synthetic RAM.
        initial={}; w.put(initial,0x40048,0x77777)
        _,_,events=decode(CODE,0x4004c,0x12345,(0,0,0),initial,'none')
        self.assertIn(('read',0x40048,0x12345),events)
    def test_identity(self):
        image=w.build.IMAGE.read_bytes(); verify(image)
        for i in range(len(CODE)):
            changed=bytearray(CODE); changed[i]^=1
            with self.assertRaisesRegex(ValueError,'instruction identity'): verify_code(bytes(changed))
        for bad in (CODE[:-1],b'\x00\x00'+CODE[2:]):
            with self.assertRaises(ValueError): decode(bad,0x20010000,1,(0,0,0),{0x40048+i:0 for i in range(4)},'none')
        changed=bytearray(image); changed[0]^=1
        with self.assertRaisesRegex(ValueError,'BIN identity'): verify(bytes(changed))

if __name__=='__main__': unittest.main()
