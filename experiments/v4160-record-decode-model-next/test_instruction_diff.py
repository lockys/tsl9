"""Synthetic successful-access comparison, not real CPU or device evidence."""
import ctypes as C
from pathlib import Path
import subprocess
import unittest

import rv32
import test_model as support

HERE = Path(__file__).resolve().parent


def evaluate(image, first, second, obj, p=0x1000, target=0x2000, word_reads=None, byte7_reads=None, capture_memory=False):
    initial = {(target+i)&rv32.MASK: v for i,v in enumerate(obj)}
    initial.update({(p+i)&rv32.MASK:(first>>(8*i))&255 for i in range(4)})
    initial.update({(p+4+i)&rv32.MASK:(second>>(8*i))&255 for i in range(4)})
    class Scripted(rv32.Memory):
        def __init__(self):
            super().__init__(initial)
            self.words = support.validate_script(word_reads,rv32.MASK)
            self.bytes7 = support.validate_script(byte7_reads,255)
        def read(self, addr, size):
            value = super().read(addr,size)
            if self.words is not None and addr == (p+4)&rv32.MASK and size == 4:
                value = next(self.words,None)
                if value is None: raise ValueError('scripted read exhausted')
            if self.bytes7 is not None and addr == (target+7)&rv32.MASK and size == 1:
                value = next(self.bytes7,None)
                if value is None: raise ValueError('scripted read exhausted')
            self.events[-1] = ('read',addr,size,value)
            return value
    mem = Scripted(); regs = [0]*32
    regs[1], regs[3], regs[10] = 0x76543211, (p-220)&rv32.MASK, target
    result, pc, stop = rv32.execute(image,regs,mem)
    if stop == 'ret':
        if pc != 0x76543210: raise ValueError('unexpected return address')
        flag = 0
    elif stop == 'tail':
        if pc != 0x12a08: raise ValueError('unexpected tail target')
        flag = 1
    else: raise ValueError('unexpected stop')
    events = [('r' if k == 'read' else 'w',a,n,v) for k,a,n,v in mem.events]
    result_tuple = (flag,[mem.bytes.get((target+i)&rv32.MASK,0) for i in range(9)],events)
    return result_tuple + (dict(mem.bytes),) if capture_memory else result_tuple


class InstructionComparison(unittest.TestCase):
    def test_synthetic_differential(self):
        image = support.BIN.read_bytes()
        for cpp in (False,True):
            with self.subTest(cpp=cpp), support.RetryingTempDirectory() as tmp:
                folder = Path(tmp); dll = folder/'model.dll'; bat = folder/'build.cmd'
                flags = '/TP /std:c++17' if cpp else '/TC /std:c11'
                bat.write_text('@echo off\ncall "'+support.VCVARS+'" >nul && cl /nologo /LD /W4 /WX /O2 '+flags+' "'+str(HERE/'model.c')+'" /Fe:"'+str(dll)+'" /Fo:"'+str(folder/'model.obj')+'" /link /INCREMENTAL:NO\nexit /b %errorlevel%\n', encoding='ascii')
                subprocess.run(['cmd.exe','/d','/c',str(bat)],cwd=tmp,check=True)
                lib = C.CDLL(str(dll)); lib.record_decode.argtypes = [C.c_uint32,C.c_uint32,support.READ,support.WRITE,C.c_void_p]; lib.record_decode.restype = C.c_uint32
                try:
                    for enabled in (0,1):
                        for copy in (0,1):
                            for d in range(32):
                                for old in (0,1,20,100,127,128,255):
                                    for dispatch in (0,1):
                                        first = (enabled<<9)|(copy<<10)|0x12340000
                                        second = 0x5a|(d<<8)|(3<<13)
                                        obj = [0,0,dispatch,0,0x11,0x22,0x33,old,0xac]
                                        self.assertEqual(evaluate(image,first,second,obj,capture_memory=True),support.run(lib,first,second,obj,capture_memory=True),(enabled,copy,d,old,dispatch))
                    scenarios = [
                        (0x200,0,[0]*9,dict(word_reads=[0x100,0x100,0x1a00],byte7_reads=[0,128])),
                        (0x200,0,[0]*9,dict(word_reads=[0xb00,0xb00,0xb00,0])),
                        (0x12340600,0x5a,[0,0,1,0,0,0,0,0,0],dict(target=0xffc)),
                        (0x12340600,0x5a,[0,0,1,0,0,0,0,0,0],dict(target=0x1000)),
                        (0x12340600,0x5a,[0,0,1,0,0,0,0,0,0],dict(p=0xfffffffc,target=0xfffffffc)),
                        (0x12340600,0x5a,[0,0,1,0,0,0,0,0,0],dict(p=0xfffffffc)),
                        (0x12340600,0x5a,[0,0,1,0,0,0,0,0,0xac],dict(target=0xfffffffc)),
                    ]
                    for first,second,obj,kw in scenarios:
                        self.assertEqual(evaluate(image,first,second,obj,capture_memory=True,**kw),support.run(lib,first,second,obj,capture_memory=True,**kw),kw)
                    # Unscripted overlap sweep: writes affect later shared reads.
                    for p in (0x1000,0xfffffffc,0xfffffff8,0):
                        for offset in range(-12,13):
                            for second in (0x5a,0x1234075a,0xffffffff):
                                obj=[0x11,0x22,1,0x44,0x55,0x66,0x77,0x88,0x99]
                                kw=dict(p=p,target=(p+offset)&rv32.MASK,capture_memory=True)
                                self.assertEqual(evaluate(image,0x12340600,second,obj,**kw),support.run(lib,0x12340600,second,obj,**kw),(p,offset,second))
                    for scripts in (dict(word_reads=[-1]),dict(word_reads=[0x100000000]),dict(word_reads=[]),dict(byte7_reads=[]),dict(byte7_reads=[256]),dict(byte7_reads=[True])):
                        with self.subTest(scripts=scripts):
                            with self.assertRaises(ValueError): evaluate(image,0x200,0x100,[0]*9,**scripts)
                            with self.assertRaises(ValueError): support.run(lib,0x200,0x100,[0]*9,**scripts)
                finally:
                    kernel = C.WinDLL('kernel32',use_last_error=True); kernel.FreeLibrary.argtypes=[C.c_void_p]
                    if not kernel.FreeLibrary(lib._handle): raise OSError('FreeLibrary failed')


if __name__ == '__main__': unittest.main()
