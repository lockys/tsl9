import ctypes as C
import hashlib
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
VCVARS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
READ = C.CFUNCTYPE(C.c_uint32, C.c_void_p, C.c_uint32, C.c_uint32)
WRITE = C.CFUNCTYPE(None, C.c_void_p, C.c_uint32, C.c_uint32, C.c_uint32)
MASK = 0xffffffff


class RetryingTempDirectory(tempfile.TemporaryDirectory):
    def cleanup(self):
        for attempt in range(20):
            try:
                return super().cleanup()
            except PermissionError:
                if attempt == 19:
                    raise
                time.sleep(0.1)


def validate_script(values, maximum):
    if values is None:
        return None
    if not isinstance(values, (list, tuple)) or any(type(v) is not int or not 0 <= v <= maximum for v in values):
        raise ValueError('invalid scripted read values')
    return iter(values)


def run(lib, first, second, obj, word_reads=None, byte7_reads=None,
        p=0x1000, target=0x2000, capture_memory=False):
    # Object is initialized first; source words take precedence on overlap.
    data = {(target+i)&MASK:v for i,v in enumerate(obj)}
    data.update({(p+i)&MASK:(first >> (8*i)) & 255 for i in range(4)})
    data.update({(p+4+i)&MASK:(second >> (8*i)) & 255 for i in range(4)})
    events = []
    scripted = validate_script(word_reads, MASK)
    byte7 = validate_script(byte7_reads, 255)
    errors = []
    def scripted_value(iterator):
        value = next(iterator, None)
        if value is None:
            errors.append('scripted read exhausted')
            return 0
        return value
    @READ
    def rd(_, addr, width):
        value = sum(data[(addr+i)&MASK] << (8*i) for i in range(width))
        if scripted is not None and addr == (p+4)&MASK and width == 4:
            value = scripted_value(scripted)
        if byte7 is not None and addr == (target+7)&MASK and width == 1:
            value = scripted_value(byte7)
        events.append(('r',addr,width,value))
        return value
    @WRITE
    def wr(_, addr, width, value):
        events.append(('w',addr,width,value))
        for i in range(width): data[(addr+i)&MASK] = (value >> (8*i)) & 255
    result = lib.record_decode(target, p-220, rd, wr, None)
    if errors:
        raise ValueError(errors[0])
    result_tuple = (result, [data[(target+i)&MASK] for i in range(9)], events)
    return result_tuple + (dict(data),) if capture_memory else result_tuple


def expected(first, second, obj):
    out = list(obj)
    if not (first & 512): return 0, out
    changed = False
    if (first >> 10) & 63:
        out[4:7] = [(first >> 16) & 255, (first >> 24) & 255, second & 255]
        changed = True
    d = (second >> 8) & 31
    if d:
        value = (((out[7] & 127) + 10*d) & 255) if d <= 10 else (10*(d-10) if d <= 20 else 0)
        out[7] = (out[7] & 128) | min(value, 100)
        changed = True
    if changed and out[2]:
        out[8] = (out[8] & 252) | ((second >> 13) & 3)
        return 1, out
    return 0, out


class Model(unittest.TestCase):
    def test_c_and_cpp(self):
        image = BIN.read_bytes()
        self.assertEqual(hashlib.sha256(image).hexdigest(), '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667')
        self.assertEqual(image[0x46a8:0x46b4].hex(), '1387c10d1c43a583858be9c3')
        for cpp in (False, True):
            with self.subTest(cpp=cpp), RetryingTempDirectory() as tmp:
                folder = Path(tmp); dll = folder/'model.dll'; bat = folder/'build.cmd'
                flags = '/TP /std:c++17' if cpp else '/TC /std:c11'
                bat.write_text('@echo off\ncall "'+VCVARS+'" >nul && cl /nologo /LD /W4 /WX /O2 '+flags+' "'+str(HERE/'model.c')+'" /Fe:"'+str(dll)+'" /Fo:"'+str(folder/'model.obj')+'" /link /INCREMENTAL:NO\nexit /b %errorlevel%\n', encoding='ascii')
                subprocess.run(['cmd.exe','/d','/c',str(bat)],cwd=tmp,check=True)
                lib = C.CDLL(str(dll)); lib.record_decode.argtypes = [C.c_uint32,C.c_uint32,READ,WRITE,C.c_void_p]; lib.record_decode.restype = C.c_uint32
                try:
                    for enabled in (0,1):
                        for copy in (0,1):
                            for d in range(32):
                                for old in (0,1,20,100,127,128,255):
                                    for dispatch in (0,1):
                                        first = (enabled<<9) | (copy<<10) | 0x12340000
                                        second = 0x5a | (d<<8) | (3<<13)
                                        obj = [0,0,dispatch,0,0x11,0x22,0x33,old,0xac]
                                        result, actual, _ = run(lib,first,second,obj)
                                        self.assertEqual((result,actual),expected(first,second,obj),(enabled,copy,d,old,dispatch))
                    # The third read can change after both earlier branch decisions.
                    # 26*10 wraps to 4 before the 100 cap, unlike a cached read.
                    result, changed, events = run(lib,0x200,0,[0]*9,word_reads=[0x100,0x100,0x1a00],byte7_reads=[0,128])
                    self.assertEqual((result,changed[7]),(0,132))
                    self.assertEqual(events,[('r',0x1000,4,0x200),('r',0x1000,4,0x200),('r',0x1004,4,0x100),('r',0x1004,4,0x100),('r',0x1004,4,0x1a00),('r',0x2007,1,0),('r',0x2007,1,128),('w',0x2007,1,132),('r',0x2002,1,0)])
                    # The >10 branch can later read zero: unsigned underflow,
                    # low-byte truncation and saturation produce 100.
                    result, changed, events = run(lib,0x200,0,[0]*9,word_reads=[0xb00,0xb00,0xb00,0])
                    self.assertEqual((result,changed[7]),(0,100))
                    self.assertEqual(events,[('r',0x1000,4,0x200),('r',0x1000,4,0x200),('r',0x1004,4,0xb00),('r',0x1004,4,0xb00),('r',0x1004,4,0xb00),('r',0x1004,4,0),('r',0x2007,1,0),('w',0x2007,1,100),('r',0x2002,1,0)])
                    # Copy stores overlap the first source word; the final
                    # object+8 store aliases the second source word.
                    result, actual, events = run(lib,0x12340600,0x5a,[0,0,1,0,0,0,0,0,0],target=0xffc)
                    self.assertEqual((result,actual),(1,[0,0,1,0,0x34,0x12,0x5a,0x12,0x58]))
                    self.assertEqual(events,[('r',0x1000,4,0x12340600),('r',0x1000,4,0x12340600),('r',0x1000,4,0x12340600),('r',0x1004,4,0x5a),('w',0x1000,1,0x34),('w',0x1001,1,0x12),('w',0x1002,1,0x5a),('r',0x1004,4,0x5a),('r',0xffe,1,1),('r',0x1004,4,0x5a),('r',0x1004,1,0x5a),('w',0x1004,1,0x58)])
                    # Here the copy stores alter the second source word before
                    # later delta reads, and the delta store changes it again.
                    result, actual, events = run(lib,0x12340600,0x5a,[0,0,1,0,0,0,0,0,0],target=0x1000)
                    self.assertEqual((result,actual),(1,[0,6,0x34,0x12,0x34,0x12,0x5a,0x50,0]))
                    self.assertEqual(events,[('r',0x1000,4,0x12340600)]*3+[('r',0x1004,4,0x5a),('w',0x1004,1,0x34),('w',0x1005,1,0x12),('w',0x1006,1,0x5a)]+[('r',0x1004,4,0x005a1234)]*4+[('r',0x1007,1,0),('w',0x1007,1,0x50),('r',0x1002,1,0x34),('r',0x1004,4,0x505a1234),('r',0x1008,1,0),('w',0x1008,1,0)])
                    # Object offsets and the second source word cross 2^32.
                    result, actual, events = run(lib,0x12340600,0x5a,[0,0,1,0,0,0,0,0,0],p=0xfffffffc,target=0x2000)
                    self.assertEqual((result,actual),(1,[0,0,1,0,0x34,0x12,0x5a,0,0]))
                    self.assertIn(('r',0,4,0x5a),events)
                    result, actual, events = run(lib,0x12340600,0x5a,[0,0,1,0,0,0,0,0,0xac],target=0xfffffffc)
                    self.assertEqual((result,actual),(1,[0,0,1,0,0x34,0x12,0x5a,0,0xac]))
                    self.assertIn(('w',0,1,0x34),events)
                    self.assertIn(('w',4,1,0xac),events)
                    # Exact ordered reads/writes for a copy-only stable case.
                    result, _, events = run(lib,0x12340600,0x5a,[0,0,1,0,0,0,0,128,0xac])
                    self.assertEqual(result,1)
                    self.assertEqual(events,[('r',0x1000,4,0x12340600),('r',0x1000,4,0x12340600),('r',0x1000,4,0x12340600),('r',0x1004,4,0x5a),('w',0x2004,1,0x34),('w',0x2005,1,0x12),('w',0x2006,1,0x5a),('r',0x1004,4,0x5a),('r',0x2002,1,1),('r',0x1004,4,0x5a),('r',0x2008,1,0xac),('w',0x2008,1,0xac)])
                finally:
                    kernel = C.WinDLL('kernel32', use_last_error=True); kernel.FreeLibrary.argtypes = [C.c_void_p]
                    if not kernel.FreeLibrary(lib._handle): raise OSError('FreeLibrary failed')


if __name__ == '__main__': unittest.main()
