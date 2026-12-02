#!/usr/bin/env python3
"""Decode the actual 0x12aa0 wrapper and compare a diagnostic host C model."""
import ctypes, hashlib, importlib.util, subprocess, tempfile, time, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('wrapper_build',HERE.parent/'v4160-dispatch-classify-148b4'/'test_iteration.py')
build=importlib.util.module_from_spec(spec); spec.loader.exec_module(build)
U=ctypes.c_uint32; MASK=0xffffffff; START=0x12aa0
CODE=bytes.fromhex('01112ac606ceefd05fc6324509e5f24005616ff03ff1f24005616f40202f')
READ=ctypes.CFUNCTYPE(U,ctypes.c_void_p,U)
WRITE=ctypes.CFUNCTYPE(None,ctypes.c_void_p,U,U)
CALL=ctypes.CFUNCTYPE(None,ctypes.c_void_p,U,U,U,U)
class Result(ctypes.Structure): _fields_=[(n,U) for n in ('pc','sp','ra','a0')]

def put(mem,addr,value):
    for i in range(4): mem[(addr+i)&MASK]=(value>>(8*i))&255

def get(mem,addr): return sum(mem[(addr+i)&MASK]<<(8*i) for i in range(4))
def sign(v,b): return v-(1<<b) if v&(1<<(b-1)) else v

def verify(image):
    if len(image)!=76800 or hashlib.sha256(image).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('BIN identity')
    verify_code(image[START-0x8000:START-0x8000+len(CODE)])
def verify_code(code):
    if code!=CODE: raise ValueError('instruction identity')

def inject(mem,sp,mode):
    if mode=='zero': put(mem,(sp+12)&MASK,0)
    elif mode=='nonzero': put(mem,(sp+12)&MASK,0x10000)
    elif mode=='ra': put(mem,(sp+28)&MASK,0xdeadbeef)
    elif mode=='both':
        put(mem,(sp+12)&MASK,0x10000); put(mem,(sp+28)&MASK,0xa5a55a5a)

def decode(code,sp,ra,a0,initial,mode):
    mem=dict(initial); events=[]; pc=START
    for _ in range(20):
        off=pc-START
        if off<0 or off+2>len(code): raise ValueError('instruction outside window')
        h=int.from_bytes(code[off:off+2],'little')
        if h==0x1101: sp=(sp-32)&MASK; pc+=2
        elif h==0xc62a: addr=(sp+12)&MASK; put(mem,addr,a0); events.append(('write',addr,a0)); pc+=2
        elif h==0xce06: addr=(sp+28)&MASK; put(mem,addr,ra); events.append(('write',addr,ra)); pc+=2
        elif h==0x4532: addr=(sp+12)&MASK; a0=get(mem,addr); events.append(('read',addr,a0)); pc+=2
        elif h==0xe509: pc=0x12ab6 if a0 else 0x12aae
        elif h==0x40f2: addr=(sp+28)&MASK; ra=get(mem,addr); events.append(('read',addr,ra)); pc+=2
        elif h==0x6105: sp=(sp+32)&MASK; pc+=2
        elif h&3==3:
            if off+4>len(code): raise ValueError('truncated')
            w=int.from_bytes(code[off:off+4],'little'); rd=(w>>7)&31
            if w&127!=0x6f or rd not in (0,1): raise ValueError('unsupported word')
            imm=((w>>31)&1)<<20 | ((w>>12)&255)<<12 | ((w>>20)&1)<<11 | ((w>>21)&1023)<<1
            target=(pc+sign(imm,21))&MASK
            if rd==0: return (target,sp,ra,a0),mem,events
            if pc!=0x12aa6 or target!=0x1070a: raise ValueError('unexpected call')
            events.append(('call',target,pc+4,sp,a0)); inject(mem,sp,mode); ra=pc+4; pc+=4
        else: raise ValueError('unsupported compressed instruction')
    raise ValueError('instruction limit')

def execute(dll,sp,ra,a0,initial,mode):
    mem=dict(initial); events=[]; errors=[]
    @READ
    def read(_,addr):
        try: v=get(mem,addr); events.append(('read',addr,v)); return v
        except Exception as e: errors.append(e); return 0
    @WRITE
    def write(_,addr,value):
        try: put(mem,addr,value); events.append(('write',addr,value))
        except Exception as e: errors.append(e)
    @CALL
    def call(_,target,ret,callsp,value):
        try: events.append(('call',target,ret,callsp,value)); inject(mem,callsp,mode)
        except Exception as e: errors.append(e)
    result=Result(); f=dll.wrapper_12aa0
    f.argtypes=[U,U,U,READ,WRITE,CALL,ctypes.c_void_p,ctypes.POINTER(Result)]; f.restype=None
    f(sp,ra,a0,read,write,call,None,ctypes.byref(result))
    if errors: raise errors[0]
    return (result.pc,result.sp,result.ra,result.a0),mem,events

class Wrapper(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        verify(build.IMAGE.read_bytes()); cls.tmp=tempfile.TemporaryDirectory(prefix='tsl9-wrapper-12aa0-'); folder=Path(cls.tmp.name)
        text=(HERE/'projection.c').read_text(encoding='utf8'); variants={'base':text}
        for name,old,new in [('precall','a0=read32(ctx,sp+12u);','/* incorrectly preserve original argument */'),('ra','ra=read32(ctx,sp+28u);','/* incorrectly preserve original return address */'),('tail','out->pc=a0?0x16dacu:0x129c4u;','out->pc=a0?0x129c4u:0x16dacu;')]:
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
    def test_decode_against_c(self):
        cases=[(sp,0x12345679,a0,{},mode) for sp in (0x20010000,0,0x10,0xffffffff) for a0 in (0,1,2,0x100,0xffffffff) for mode in ('none','zero','nonzero','ra','both')]
        for lang in ('c','cpp'):
            caught={name:False for name in ('precall','ra','tail')}
            for args in cases:
                want=decode(CODE,*args); self.assertEqual(execute(self.dlls[lang,'base'],*args),want,(lang,args))
                for name in caught:
                    if execute(self.dlls[lang,name],*args)!=want: caught[name]=True
            self.assertTrue(all(caught.values()),(lang,caught))
        # Callback writes, not its returned register, select the later path.
        self.assertEqual(decode(CODE,0x20010000,1,0,{},'nonzero')[0],(0x16dac,0x20010000,1,0x10000))
        self.assertEqual(decode(CODE,0x20010000,1,1,{},'zero')[0],(0x129c4,0x20010000,1,0))
    def test_identity_and_unsupported(self):
        image=build.IMAGE.read_bytes(); verify(image)
        for i in range(len(CODE)):
            changed=bytearray(CODE); changed[i]^=1
            with self.assertRaisesRegex(ValueError,'instruction identity'): verify_code(bytes(changed))
        for bad in (CODE[:-1],b'\x00\x00'+CODE[2:]):
            with self.assertRaises(ValueError): decode(bad,0x20010000,1,1,{},'none')
        changed=bytearray(image); changed[0]^=1
        with self.assertRaisesRegex(ValueError,'BIN identity'): verify(bytes(changed))

if __name__=='__main__': unittest.main()
