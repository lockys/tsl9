#!/usr/bin/env python3
"""Decode 0x90b0 entry and compare with host C, under synthetic RAM assumptions."""
import ctypes,hashlib,importlib.util,subprocess,tempfile,time,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('w1061c',HERE.parent/'v4160-call-wrapper-1061c'/'test_projection.py')
w=importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
M=0xffffffff; U=ctypes.c_uint32; START=0x90b0; TABLE=0x2000be08
CODE=bytes.fromhex('411197370020938767d522c426c206c60144be843d47d4436394a604')
LOAD=ctypes.CFUNCTYPE(U,ctypes.c_void_p,U); STORE=ctypes.CFUNCTYPE(None,ctypes.c_void_p,U,U)
class Result(ctypes.Structure): _fields_=[(x,U) for x in ('pc','sp','ra','s0','s1','a0','a4','a5')]

def verify(image):
    if len(image)!=76800 or hashlib.sha256(image).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('BIN identity')
    if image[START-0x8000:START-0x8000+len(CODE)]!=CODE: raise ValueError('instruction identity')
def read(mem,addr): return sum(mem[(addr+i)&M]<<(8*i) for i in range(4))
def write(mem,addr,value):
    for i in range(4): mem[(addr+i)&M]=(value>>(8*i))&255

def decode(code,sp,ra,s0,s1,a0,initial):
    mem=dict(initial); ev=[]; pc=START; r={2:sp,1:ra,8:s0,9:s1,10:a0,13:0,14:0,15:0}
    for _ in range(20):
        off=pc-START
        if off<0 or off+2>len(code): raise ValueError('truncated')
        h=int.from_bytes(code[off:off+2],'little')
        if h&3!=3:
            if h==0x1141: r[2]=(r[2]-16)&M
            elif h in (0xc422,0xc226,0xc606):
                src,offset={0xc422:(8,8),0xc226:(9,4),0xc606:(1,12)}[h]; addr=(r[2]+offset)&M
                write(mem,addr,r[src]); ev.append(('store32',addr,r[src]))
            elif h==0x4401: r[8]=0
            elif h==0x84be: r[9]=r[15]
            elif h==0x473d: r[14]=15
            elif h==0x43d4:
                addr=(r[15]+4)&M; r[13]=read(mem,addr); ev.append(('load32',addr,r[13]))
            else: raise ValueError('unsupported compressed instruction')
            pc+=2; continue
        if off+4>len(code): raise ValueError('truncated')
        ins=int.from_bytes(code[off:off+4],'little'); op=ins&127; rd=(ins>>7)&31; rs1=(ins>>15)&31
        if op==0x17 and rd==15: r[15]=(pc+(ins&0xfffff000))&M; pc+=4
        elif op==0x13 and rd==15 and rs1==15 and (ins>>12)&7==0: r[15]=(r[15]+w.w.w.sign(ins>>20,12))&M; pc+=4
        elif op==0x63 and (ins>>12)&7==1 and rs1==13 and (ins>>20)&31==10:
            imm=((ins>>31)&1)<<12 | ((ins>>7)&1)<<11 | ((ins>>25)&63)<<5 | ((ins>>8)&15)<<1
            pc=(pc+w.w.w.sign(imm,13) if r[13]!=r[10] else pc+4)&M
            return (pc,r[2],r[1],r[8],r[9],r[10],r[14],r[15]),mem,ev
        else: raise ValueError('unsupported instruction')
    raise ValueError('instruction limit')

def execute(dll,sp,ra,s0,s1,a0,initial):
    mem=dict(initial); ev=[]; errors=[]
    @LOAD
    def load(_,addr):
        try:
            v=read(mem,addr); ev.append(('load32',addr,v)); return v
        except Exception as e: errors.append(e); return 0
    @STORE
    def store(_,addr,val):
        try: write(mem,addr,val); ev.append(('store32',addr,val))
        except Exception as e: errors.append(e)
    result=Result(); fn=dll.entry_90b0; fn.argtypes=[U,U,U,U,U,LOAD,STORE,ctypes.c_void_p,ctypes.POINTER(Result)]; fn.restype=None
    fn(sp,ra,s0,s1,a0,load,store,None,ctypes.byref(result))
    if errors: raise errors[0]
    return tuple(getattr(result,n) for n,_ in Result._fields_),mem,ev

class Entry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        verify(w.w.w.build.IMAGE.read_bytes()); cls.tmp=tempfile.TemporaryDirectory(prefix='tsl9-90b0-'); d=Path(cls.tmp.name); cls.dlls={}
        base=(HERE/'entry.c').read_text(encoding='utf8')
        variants={'good':base,'table':base.replace('0x2000be08u','0x2000be0cu'),'order':base.replace('store(ctx,sp+8u,s0); store(ctx,sp+4u,s1);','store(ctx,sp+4u,s1); store(ctx,sp+8u,s0);'),'branch':base.replace('!=a0 ?','==a0 ?')}
        if len(set(variants.values()))!=4: raise ValueError('mutation failed')
        for lang,flags in [('c','/TC /std:c11'),('cpp','/TP /std:c++17')]:
            for name,source in variants.items():
                src=d/(lang+name+'.c'); dll=d/(lang+name+'.dll'); bat=d/'build.cmd'; src.write_text(source,encoding='utf8')
                bat.write_text('@call "'+str(w.w.w.build.VCVARS)+'" >nul\n@if errorlevel 1 exit /b 1\n@cl /nologo /W4 /LD '+flags+' "'+str(src)+'" /Fe:"'+str(dll)+'"\n@exit /b %errorlevel%\n',encoding='utf8')
                subprocess.run(['cmd.exe','/d','/c',str(bat)],cwd=d,check=True,stdout=subprocess.DEVNULL); cls.dlls[lang,name]=ctypes.CDLL(str(dll))
    @classmethod
    def tearDownClass(cls):
        for dll in cls.dlls.values(): ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(dll._handle))
        cls.dlls.clear()
        for i in range(10):
            try: cls.tmp.cleanup(); break
            except PermissionError:
                if i==9: raise
                time.sleep(.2)
    def test_compiled_and_decoder(self):
        for sp in [0,0xffffffff,0x20010000]+list(range(TABLE-4,TABLE+28)):
            for value in (0,0x12345678,0xffffffff):
                mem={}; write(mem,TABLE+4,value); write(mem,TABLE+8,0x87654321)
                args=(sp,0x33445566,0x12345678,0x99887766,value,mem); expected=decode(CODE,*args)
                for lang in ('c','cpp'): self.assertEqual(execute(self.dlls[lang,'good'],*args),expected,(lang,hex(sp),hex(value)))
    def test_saved_register_can_replace_first_table_key(self):
        for sp,overwritten in [(TABLE+8,0x33445566),(TABLE+12,0x12345678),(TABLE+16,0x99887766)]:
            mem={}; write(mem,TABLE+4,0xaaaaaaaa); args=(sp,0x33445566,0x12345678,0x99887766,overwritten,mem)
            result,_,events=decode(CODE,*args); self.assertEqual(result[0],0x90cc)
            self.assertEqual(events[-1],('load32',TABLE+4,overwritten))
        mem={}; write(mem,TABLE+4,0xaaaaaaaa); write(mem,TABLE+8,0xbbbbbbbb); args=(0x20010000,0x33445566,0x12345678,0x99887766,0xaaaaaaaa,mem)
        baseline=decode(CODE,*args)
        for lang in ('c','cpp'):
            for mutant in ('table','order','branch'): self.assertNotEqual(execute(self.dlls[lang,mutant],*args),baseline,(lang,mutant))
    def test_1061c_tail_and_table_alias(self):
        # 0x1070a's nested stack is 16 bytes below its entry, assuming intervening calls preserve sp.
        nested_sp=TABLE+12; outer_sp=nested_sp+16
        mem={}; write(mem,TABLE+4,0xabcdef01)
        inner,mem,inner_events=w.decode(w.CODE,nested_sp,0x10718,(0,7,8),mem)
        self.assertEqual(inner,(0x90b0,nested_sp,0x10718,0x1061c,7,8))
        self.assertEqual(inner_events,[('write_byte',0x2000bfb8,0)])
        self.assertEqual(outer_sp,0x2000be24)
        args=(inner[1],inner[2],0x1061c,0x12345678,inner[3],mem)
        expected=decode(CODE,*args)
        self.assertEqual(expected[0][0],0x90cc)
        self.assertEqual(expected[2][-1],('load32',TABLE+4,0x1061c))
        for lang in ('c','cpp'): self.assertEqual(execute(self.dlls[lang,'good'],*args),expected)
    def test_identity_and_truncation(self):
        image=w.w.w.build.IMAGE.read_bytes(); verify(image)
        for i in range(len(CODE)):
            changed=bytearray(image); changed[START-0x8000+i]^=1
            with self.assertRaisesRegex(ValueError,'BIN identity'): verify(bytes(changed))
        mem={}; write(mem,TABLE+4,0)
        with self.assertRaises(ValueError): decode(CODE[:-1],0,0,0,0,0,mem)
        with self.assertRaises(KeyError): decode(CODE,0,0,0,0,0,{})
if __name__=='__main__': unittest.main()
