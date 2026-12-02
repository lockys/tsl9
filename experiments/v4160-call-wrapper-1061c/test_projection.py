#!/usr/bin/env python3
"""Original 0x1061c instructions, C projection, and 0x1070a composition."""
import ctypes, hashlib, importlib.util, subprocess, tempfile, time, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('w1070a',HERE.parent/'v4160-call-wrapper-1070a'/'test_projection.py')
w=importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
U=ctypes.c_uint32; M=0xffffffff; START=0x1061c
CODE=bytes.fromhex('97c7ff1f238e079817050000130585ff6f805fa8')
WRITE=ctypes.CFUNCTYPE(None,ctypes.c_void_p,U,ctypes.c_uint8)
class Result(ctypes.Structure): _fields_=[(x,U) for x in ('pc','sp','ra','a0','a1','a2')]

def verify(image):
    if len(image)!=76800 or hashlib.sha256(image).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('BIN identity')
    verify_code(image[START-0x8000:START-0x8000+len(CODE)])
def verify_code(code):
    if code!=CODE: raise ValueError('instruction identity')

def decode(code,sp,ra,regs,initial):
    mem=dict(initial); events=[]; r={10:regs[0],11:regs[1],12:regs[2],15:0}; pc=START
    for _ in range(8):
        off=pc-START
        if off<0 or off+4>len(code): raise ValueError('truncated or outside instruction')
        word=int.from_bytes(code[off:off+4],'little'); op=word&127; rd=(word>>7)&31; rs1=(word>>15)&31
        if op==0x17 and rd in (10,15): r[rd]=(pc+(word&0xfffff000))&M; pc+=4
        elif op==0x23 and (word>>12)&7==0 and rs1==15 and (word>>20)&31==0:
            imm=((word>>25)<<5)|((word>>7)&31); addr=(r[15]+w.w.sign(imm,12))&M
            mem[addr]=0; events.append(('write_byte',addr,0)); pc+=4
        elif op==0x13 and rd==10 and rs1==10 and (word>>12)&7==0:
            r[10]=(r[10]+w.w.sign(word>>20,12))&M; pc+=4
        elif op==0x6f and rd==0:
            imm=((word>>31)&1)<<20 | ((word>>12)&255)<<12 | ((word>>20)&1)<<11 | ((word>>21)&1023)<<1
            return ((pc+w.w.sign(imm,21))&M,sp,ra,r[10],r[11],r[12]),mem,events
        else: raise ValueError('unsupported instruction')
    raise ValueError('instruction limit')

def execute(dll,sp,ra,regs,initial):
    mem=dict(initial); events=[]; errors=[]
    @WRITE
    def write(_,addr,value):
        try: mem[addr]=value; events.append(('write_byte',addr,value))
        except Exception as e: errors.append(e)
    out=Result(); fn=dll.wrapper_1061c
    fn.argtypes=[U,U,U,U,U,WRITE,ctypes.c_void_p,ctypes.POINTER(Result)]; fn.restype=None
    fn(sp,ra,*regs,write,None,ctypes.byref(out))
    if errors: raise errors[0]
    return (out.pc,out.sp,out.ra,out.a0,out.a1,out.a2),mem,events

def composition(inner,outer,sp,ra):
    mem={}; w.w.put(mem,0x40048,0x11111); observed=[]
    def effect(mem,target,ret,callsp,regs,mode):
        if ret!=0x10718: return w.effect(mem,target,ret,callsp,regs,mode)
        if target!=0x1061c: raise ValueError('incorrect direct call')
        result,newmem,events=inner(callsp,ret,regs,mem)
        mem.clear(); mem.update(newmem); observed.extend(events)
        pc,newsp,newra,a0,a1,a2=result
        if (pc,newsp,newra)!=(0x90b0,callsp,ret): raise ValueError('unexpected inner tail')
        # Explicit synthetic effect for tail target 0x90b0, assumed to return
        # to 0x10718 with the same stack. No claim about real provider behavior.
        return w.effect(mem,pc,ret,callsp,(a0,a1,a2),'none')
    return (*outer(w.CODE,sp,ra,(7,8,9),mem,'none',effect),observed)

class Wrapper(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        image=w.w.build.IMAGE.read_bytes(); verify(image); w.verify(image)
        cls.tmp=tempfile.TemporaryDirectory(prefix='tsl9-wrapper-1061c-'); folder=Path(cls.tmp.name); cls.dlls={}
        base=(HERE/'projection.c').read_text(encoding='utf8'); variants={'inner':base,'outer':(HERE.parent/'v4160-call-wrapper-1070a'/'projection.c').read_text(encoding='utf8')}
        for name,old,new in [('address','0x2000bfb8u','0x2000bfb9u'),('value','0x2000bfb8u,0u','0x2000bfb8u,1u'),('tail','out->pc=0x90b0u','out->pc=0x90b2u')]:
            if base.count(old)!=1: raise ValueError('mutation anchor '+name)
            variants[name]=base.replace(old,new)
        for lang,flag in [('c','/TC /std:c11'),('cpp','/TP /std:c++17')]:
            for name,source in variants.items():
                src=folder/(lang+name+'.c'); dll=folder/(lang+name+'.dll'); bat=folder/'build.cmd'; src.write_text(source,encoding='utf8')
                bat.write_text('@call "'+str(w.w.build.VCVARS)+'" >nul\n@if errorlevel 1 exit /b 1\n@cl /nologo /W4 /LD '+flag+' "'+str(src)+'" /Fe:"'+str(dll)+'"\n@exit /b %errorlevel%\n',encoding='utf8')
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
    def test_instruction_projection(self):
        for sp in (0,0x20010000,0xffffffff):
            for a0 in (0,1,0xffffffff):
                initial={0x2000bfb8:0x77}; args=(sp,0x12345679,(a0,5,6),initial)
                expected=decode(CODE,*args)
                self.assertEqual(expected[0],(0x90b0,sp,0x12345679,0x1061c,5,6))
                for lang in ('c','cpp'):
                    self.assertEqual(execute(self.dlls[lang,'inner'],*args),expected)
                    for mutant in ('address','value','tail'): self.assertNotEqual(execute(self.dlls[lang,mutant],*args),expected)
    def test_composition_saved_return_alias(self):
        for sp in (0x20010000,0x2000bfbc,0x2000bfbd,0):
            reference=composition(lambda *a:decode(CODE,*a),w.decode,sp,0x12345679)
            for lang in ('c','cpp'):
                actual=composition(lambda *a:execute(self.dlls[lang,'inner'],*a),lambda code,*a:w.execute(self.dlls[lang,'outer'],*a),sp,0x12345679)
                self.assertEqual(actual,reference,(lang,sp))
            result,mem,events,inner_events=reference
            self.assertEqual(inner_events,[('write_byte',0x2000bfb8,0)])
            self.assertEqual(result[0],0x90b0)
            if sp==0x2000bfbc: self.assertEqual(result[2],0x12345600)
            if sp==0x20010000: self.assertEqual(result[2],0x12345679)
    def test_identity(self):
        image=w.w.build.IMAGE.read_bytes(); verify(image)
        for i in range(len(CODE)):
            altered=bytearray(CODE); altered[i]^=1
            with self.assertRaisesRegex(ValueError,'instruction identity'): verify_code(bytes(altered))
        with self.assertRaises(ValueError): decode(CODE[:-1],0,0,(0,0,0),{})
        altered=bytearray(image); altered[0]^=1
        with self.assertRaisesRegex(ValueError,'BIN identity'): verify(bytes(altered))

if __name__=='__main__': unittest.main()
