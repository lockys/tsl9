#!/usr/bin/env python3
"""Finite original-instruction interpreter versus a host C event projection."""
import ctypes, hashlib, importlib.util, subprocess, tempfile, time, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('wrapper_prev',HERE.parent/'v4160-call-wrapper-12aa0'/'test_projection.py')
prev=importlib.util.module_from_spec(spec); spec.loader.exec_module(prev)
build=prev.build; U=ctypes.c_uint32; MASK=0xffffffff; START=0x12a6e
CODE=bytes.fromhex('39712ac606deefd07fc9324505e1854702d42304f1026808854702ce02d002d23ed6ef602011f25021618280ef40801dddbf')
READ=ctypes.CFUNCTYPE(U,ctypes.c_void_p,U)
WRITE=ctypes.CFUNCTYPE(None,ctypes.c_void_p,U,U,U)
CALL=ctypes.CFUNCTYPE(U,ctypes.c_void_p,U,U,U,U)
class Result(ctypes.Structure): _fields_=[(n,U) for n in ('pc','sp','ra','a0')]

def store(mem,addr,value,width):
    for i in range(width): mem[(addr+i)&MASK]=(value>>(i*8))&255

def callback(mem,target,sp,mode):
    # Caller-supplied effects, not claims about any actual provider.
    if target==0x1070a:
        if mode in ('force_zero','both'): store(mem,sp+12,0,4)
        if mode=='force_nonzero': store(mem,sp+12,0x10000,4)
        return 0xfedcba98
    if mode in ('modify_ra','both'): store(mem,sp+60,0xabcdef13,4)
    if mode=='both' and target==0x18ba2: store(mem,sp+28,0x65,1)
    return (target ^ 0x98765432)&MASK

def verify(image):
    if len(image)!=76800 or hashlib.sha256(image).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('BIN identity')
    verify_code(image[START-0x8000:START-0x8000+len(CODE)])
def verify_code(code):
    if code!=CODE: raise ValueError('instruction identity')

def decode(code,sp,ra,a0,initial,mode):
    mem=dict(initial); events=[]; pc=START; a5=0
    def wr(addr,value,width):
        addr &= MASK; value &= (1<<(8*width))-1
        store(mem,addr,value,width); events.append(('write',addr,value,width))
    def rd(addr):
        addr &= MASK; v=prev.get(mem,addr); events.append(('read',addr,v)); return v
    for _ in range(40):
        off=pc-START
        if off<0 or off+2>len(code): raise ValueError('instruction outside window')
        h=int.from_bytes(code[off:off+2],'little')
        if h==0x7139: sp=(sp-64)&MASK; pc+=2
        elif h==0xc62a: wr(sp+12,a0,4); pc+=2
        elif h==0xde06: wr(sp+60,ra,4); pc+=2
        elif h==0x4532: a0=rd(sp+12); pc+=2
        elif h==0xe105: pc=0x12a9a if a0 else 0x12a7c
        elif h==0x4785: a5=1; pc+=2
        elif h==0xd402: wr(sp+40,0,4); pc+=2
        elif h==0x0868: a0=(sp+28)&MASK; pc+=2
        elif h==0xce02: wr(sp+28,0,4); pc+=2
        elif h==0xd002: wr(sp+32,0,4); pc+=2
        elif h==0xd202: wr(sp+36,0,4); pc+=2
        elif h==0xd63e: wr(sp+44,a5,4); pc+=2
        elif h==0x50f2: ra=rd(sp+60); pc+=2
        elif h==0x6121: sp=(sp+64)&MASK; pc+=2
        elif h==0x8082: return (ra&~1,sp,ra,a0),mem,events
        elif h==0xbfdd: pc=0x12a94
        elif h&3==3:
            if off+4>len(code): raise ValueError('truncated instruction')
            w=int.from_bytes(code[off:off+4],'little')
            if w==0x02f10423: wr(sp+40,a5,1); pc+=4; continue
            if w&127!=0x6f or (w>>7)&31!=1: raise ValueError('unsupported word')
            imm=((w>>31)&1)<<20 | ((w>>12)&255)<<12 | ((w>>20)&1)<<11 | ((w>>21)&1023)<<1
            target=(pc+prev.sign(imm,21))&MASK
            if (pc,target) not in ((0x12a74,0x1070a),(0x12a90,0x18ba2),(0x12a9a,0x16c72)): raise ValueError('unexpected call')
            events.append(('call',target,pc+4,sp,a0)); a0=callback(mem,target,sp,mode); ra=pc+4; pc+=4
        else: raise ValueError('unsupported compressed instruction')
    raise ValueError('instruction limit')

def execute(dll,sp,ra,a0,initial,mode):
    mem=dict(initial); events=[]; errors=[]
    @READ
    def read(_,addr):
        try: v=prev.get(mem,addr); events.append(('read',addr,v)); return v
        except Exception as e: errors.append(e); return 0
    @WRITE
    def write(_,addr,value,width):
        try: store(mem,addr,value,width); events.append(('write',addr,value,width))
        except Exception as e: errors.append(e)
    @CALL
    def call(_,target,ret,callsp,value):
        try: events.append(('call',target,ret,callsp,value)); return callback(mem,target,callsp,mode)
        except Exception as e: errors.append(e); return 0
    out=Result(); f=dll.wrapper_12a6e
    f.argtypes=[U,U,U,READ,WRITE,CALL,ctypes.c_void_p,ctypes.POINTER(Result)]; f.restype=None
    f(sp,ra,a0,read,write,call,None,ctypes.byref(out))
    if errors: raise errors[0]
    return (out.pc,out.sp,out.ra,out.a0),mem,events

class Wrapper(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        verify(build.IMAGE.read_bytes()); cls.tmp=tempfile.TemporaryDirectory(prefix='tsl9-wrapper-12a6e-'); folder=Path(cls.tmp.name)
        text=(HERE/'projection.c').read_text(encoding='utf8'); variants={'base':text}
        for name,old,new in [('branch','if (a0==0u)', 'if (a0!=0u)'),('descriptor','write(ctx,sp+44u,1u,4u);','write(ctx,sp+44u,0u,4u);'),('order','write(ctx,sp+40u,0u,4u);\n        write(ctx,sp+40u,1u,1u);','write(ctx,sp+40u,1u,1u);\n        write(ctx,sp+40u,0u,4u);'),('return','ra=read32(ctx,sp+60u);','/* incorrect: preserve original ra */')]:
            if text.count(old)!=1: raise ValueError('mutation anchor '+name)
            variants[name]=text.replace(old,new)
        cls.dlls={}
        for lang,flag in [('c','/TC /std:c11'),('cpp','/TP /std:c++17')]:
            for name,source in variants.items():
                src=folder/(lang+name+'.c'); dll=folder/(lang+name+'.dll'); bat=folder/'build.cmd'; src.write_text(source,encoding='utf8')
                bat.write_text('@call "'+str(build.VCVARS)+'" >nul\n@if errorlevel 1 exit /b 1\n@cl /nologo /W4 /LD '+flag+' "'+str(src)+'" /Fe:"'+str(dll)+'"\n@exit /b %errorlevel%\n',encoding='utf8')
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
    def test_decoder_against_c(self):
        cases=[(sp,0x12345679,a0,{},mode) for sp in (0x20010000,0,0x10,0xffffffff) for a0 in (0,1,2,0x100,0xffffffff) for mode in ('none','force_zero','force_nonzero','modify_ra','both')]
        for lang in ('c','cpp'):
            caught={name:False for name in ('branch','descriptor','order','return')}
            for args in cases:
                want=decode(CODE,*args); self.assertEqual(execute(self.dlls[lang,'base'],*args),want,(lang,args))
                for name in caught:
                    if execute(self.dlls[lang,name],*args)!=want: caught[name]=True
            self.assertTrue(all(caught.values()),(lang,caught))
        result,mem,events=decode(CODE,0x20010000,1,1,{},'both')
        self.assertEqual(result[0:3],(0xabcdef12,0x20010000,0xabcdef13))
        self.assertEqual([e[1] for e in events if e[0]=='call'],[0x1070a,0x18ba2])
        self.assertEqual(mem[0x20010000-64+28],0x65)
        _,mem,events=decode(CODE,0x20010000,1,0,{},'none')
        base=0x20010000-64
        self.assertEqual(bytes(mem[base+28+i] for i in range(20)),bytes.fromhex('0000000000000000000000000100000001000000'))
        self.assertIn(('call',0x18ba2,0x12a94,base,base+28),events)
        self.assertEqual([e for e in events if e[0]=='write'][2:4],[('write',base+40,0,4),('write',base+40,1,1)])
    def test_identity(self):
        image=build.IMAGE.read_bytes(); verify(image)
        for i in range(len(CODE)):
            changed=bytearray(CODE); changed[i]^=1
            with self.assertRaisesRegex(ValueError,'instruction identity'): verify_code(bytes(changed))
        for bad in (CODE[:-1],b'\x00\x00'+CODE[2:]):
            with self.assertRaises(ValueError): decode(bad,0x20010000,1,1,{},'none')
        changed=bytearray(image); changed[0]^=1
        with self.assertRaisesRegex(ValueError,'BIN identity'): verify(bytes(changed))

if __name__=='__main__': unittest.main()
