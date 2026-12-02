#!/usr/bin/env python3
"""Bounded original instructions for the 0x90b0 scan continuation."""
import ctypes,hashlib,importlib.util,subprocess,tempfile,time,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('entry',HERE/'test_entry.py'); entry=importlib.util.module_from_spec(spec); spec.loader.exec_module(entry)
M=0xffffffff; U=ctypes.c_uint32; START=0x9110
CODE=bytes.fromhex('0504b107e319e4fab24022449244054541018280')

class ScanResult(ctypes.Structure): _fields_=entry.Result._fields_

def verify(image):
    if len(image)!=76800 or hashlib.sha256(image).hexdigest()!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667': raise ValueError('BIN identity')
    if image[START-0x8000:START-0x8000+len(CODE)]!=CODE: raise ValueError('instruction identity')

def decode(code,state,initial):
    pc,sp,ra,s0,s1,a0,a4,a5=state; mem=dict(initial); events=[]
    if pc!=START: raise ValueError('entry must be 0x9110')
    def load(addr):
        addr&=M; v=entry.read(mem,addr); events.append(('load32',addr,v)); return v
    for _ in range(160):
        if pc==0x90cc: break
        if pc==0x90c6:
            a3=load((a5+4)&M)
            pc=0x9110 if a3!=a0 else 0x90cc
            continue
        off=pc-START
        if off<0 or off+2>len(code): raise ValueError('instruction bounds')
        h=int.from_bytes(code[off:off+2],'little')
        if h&3!=3:
            if h==0x0405: s0=(s0+1)&M
            elif h==0x07b1: a5=(a5+12)&M
            elif h==0x40b2: ra=load(sp+12)
            elif h==0x4422: s0=load(sp+8)
            elif h==0x4492: s1=load(sp+4)
            elif h==0x4505: a0=1
            elif h==0x0141: sp=(sp+16)&M
            elif h==0x8082: pc=ra&~1; break
            else: raise ValueError('unsupported compressed')
            pc+=2; continue
        if off+4>len(code): raise ValueError('truncated')
        ins=int.from_bytes(code[off:off+4],'little')
        if ins&127!=0x63 or (ins>>12)&7!=1 or (ins>>15)&31!=8 or (ins>>20)&31!=14: raise ValueError('unsupported branch')
        imm=((ins>>31)&1)<<12 | ((ins>>7)&1)<<11 | ((ins>>25)&63)<<5 | ((ins>>8)&15)<<1
        pc=(pc+entry.w.w.w.sign(imm,13) if s0!=a4 else pc+4)&M
    else: raise ValueError('instruction budget')
    return (pc,sp,ra,s0,s1,a0,a4,a5),mem,events

def execute(dll,state,initial):
    pc,sp,ra,s0,s1,a0,a4,a5=state
    if pc!=START: raise ValueError('entry must be 0x9110')
    mem=dict(initial); events=[]; errors=[]
    @entry.LOAD
    def load(_,addr):
        try:
            v=entry.read(mem,addr); events.append(('load32',addr,v)); return v
        except Exception as ex: errors.append(ex); return 0
    result=ScanResult(); fn=dll.scan_9110; fn.argtypes=[U,U,U,U,U,U,U,entry.LOAD,ctypes.c_void_p,ctypes.POINTER(ScanResult)]; fn.restype=None
    fn(sp,ra,s0,s1,a0,a4,a5,load,None,ctypes.byref(result))
    if errors: raise errors[0]
    return tuple(getattr(result,n) for n,_ in result._fields_),mem,events

class Scan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        verify(entry.w.w.w.build.IMAGE.read_bytes()); entry.verify(entry.w.w.w.build.IMAGE.read_bytes())
        cls.tmp=tempfile.TemporaryDirectory(prefix='tsl9-9110-'); folder=Path(cls.tmp.name); cls.dlls={}
        base=(HERE/'scan.c').read_text(encoding='utf8')
        variants={'good':base,'stride':base.replace('a5+=12u','a5+=8u'),'exit':base.replace('s0==a4','s0==a4-1u'),'restore':base.replace('ra=load(ctx,sp+12u); s0=load(ctx,sp+8u);','s0=load(ctx,sp+8u); ra=load(ctx,sp+12u);')}
        if len(set(variants.values()))!=4: raise ValueError('mutation failed')
        for lang,flags in [('c','/TC /std:c11'),('cpp','/TP /std:c++17')]:
            for name,text in variants.items():
                src=folder/(lang+name+'.c'); dll=folder/(lang+name+'.dll'); bat=folder/'build.cmd'; src.write_text(text,encoding='utf8')
                bat.write_text('@call "'+str(entry.w.w.w.build.VCVARS)+'" >nul\n@if errorlevel 1 exit /b 1\n@cl /nologo /W4 /LD '+flags+' "'+str(src)+'" /Fe:"'+str(dll)+'"\n@exit /b %errorlevel%\n',encoding='utf8')
                subprocess.run(['cmd.exe','/d','/c',str(bat)],cwd=folder,check=True,stdout=subprocess.DEVNULL); cls.dlls[lang,name]=ctypes.CDLL(str(dll))
    @classmethod
    def tearDownClass(cls):
        for dll in cls.dlls.values(): ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(dll._handle))
        cls.dlls.clear()
        for i in range(10):
            try: cls.tmp.cleanup(); break
            except PermissionError:
                if i==9: raise
                time.sleep(.2)
    @staticmethod
    def prepare(match,sp=0x20010000,duplicate=False):
        mem={}; key=0x11110000
        for i in range(15): entry.write(mem,entry.TABLE+4+12*i,(key if i==match or duplicate and i==12 else key+i+1))
        # Populate other words, allowing intentionally wrong-stride probes to execute.
        for i in range(0,192,4):
            for j in range(4): mem.setdefault(entry.TABLE+i+j,0x5a)
        state,mem,events=entry.decode(entry.CODE,sp,0x12345679,0x33445566,0x778899aa,key,mem)
        return state,mem,events
    def test_all_slots_and_absence(self):
        for match in list(range(15))+[None]:
            state,mem,prefix=self.prepare(match)
            if match==0:
                self.assertEqual(state[0],0x90cc); continue
            self.assertEqual(state[0],START)
            expected=decode(CODE,state,mem)
            for lang in ('c','cpp'): self.assertEqual(execute(self.dlls[lang,'good'],state,mem),expected,(lang,match))
            result,_,events=expected
            if match is None:
                self.assertEqual((result[0],result[1],result[2],result[3],result[4],result[5]),(0x12345678,0x20010000,0x12345679,0x33445566,0x778899aa,1))
                self.assertEqual(len(events),17) # remaining 14 table words, then 3 frame loads
            else:
                self.assertEqual(result[0],0x90cc); self.assertEqual(result[3],match); self.assertEqual(len(events),match)
    def test_duplicate_first_match_and_shared_memory(self):
        state,mem,_=self.prepare(2,duplicate=True); self.assertEqual(decode(CODE,state,mem)[0][3],2)
        # Entry saves overwrite the key at index 1 before the loop reads it.
        key=0x11110000; target=entry.TABLE+16; sp=target+8
        state,mem,events=self.prepare(None,sp=sp)
        # saved s0 was 0x33445566 at target, not the original index-1 value
        self.assertEqual(entry.read(mem,target),0x33445566)
        self.assertEqual(state[0],START)
        # Set input a0 to saved value only by constructing table index 0 to mismatch it.
        pc,sp,ra,s0,s1,_,a4,a5=state; state=(pc,sp,ra,s0,s1,0x33445566,a4,a5)
        result,_,trace=decode(CODE,state,mem); self.assertEqual((result[0],result[3]),(0x90cc,1))
        self.assertEqual(trace[0],('load32',target,0x33445566))
        for lang in ('c','cpp'): self.assertEqual(execute(self.dlls[lang,'good'],state,mem),decode(CODE,state,mem))
    def test_mutants_and_identity(self):
        state,mem,_=self.prepare(None); expected=decode(CODE,state,mem)
        for lang in ('c','cpp'):
            for mutant in ('stride','exit','restore'): self.assertNotEqual(execute(self.dlls[lang,mutant],state,mem),expected,(lang,mutant))
        image=entry.w.w.w.build.IMAGE.read_bytes()
        for i in range(len(CODE)):
            changed=bytearray(image); changed[START-0x8000+i]^=1
            with self.assertRaisesRegex(ValueError,'BIN identity'): verify(bytes(changed))
        with self.assertRaises(ValueError): decode(CODE[:-1],state,mem)
if __name__=='__main__': unittest.main()
