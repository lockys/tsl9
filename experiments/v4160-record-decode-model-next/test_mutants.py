"""Compile real C/C++ mutants; demonstrate changing-read fixtures detect them."""
import ctypes as C
from pathlib import Path
import subprocess
import unittest

import test_model as support

HERE = Path(__file__).resolve().parent


class Mutants(unittest.TestCase):
    def test_wrap_and_cached_read(self):
        original = (HERE / 'model.c').read_text(encoding='utf-8')
        cases = [
            ('omit-wrap', '            a5 &= 255u;', '            /* removed */', 228),
            ('cache-read', '            a3 = (rd(ctx, p + 4u, 4) >> 8) & 31u;', '            a3 = a5;', 138),
        ]
        for cpp in (False, True):
            for name, old, new, expected in cases:
                with self.subTest(cpp=cpp, mutant=name), support.RetryingTempDirectory() as tmp:
                    self.assertGreaterEqual(original.count(old), 1)
                    folder = Path(tmp)
                    source = folder / 'model.c'; source.write_text(original.replace(old, new, 1), encoding='utf-8')
                    dll = folder / 'model.dll'; bat = folder / 'build.cmd'
                    flags = '/TP /std:c++17' if cpp else '/TC /std:c11'
                    bat.write_text('@echo off\ncall "'+support.VCVARS+'" >nul && cl /nologo /LD /W4 /WX /O2 '+flags+' "'+str(source)+'" /Fe:"'+str(dll)+'" /Fo:"'+str(folder/'model.obj')+'" /link /INCREMENTAL:NO\nexit /b %errorlevel%\n', encoding='ascii')
                    subprocess.run(['cmd.exe','/d','/c',str(bat)],cwd=tmp,check=True)
                    lib = C.CDLL(str(dll))
                    lib.record_decode.argtypes = [C.c_uint32,C.c_uint32,support.READ,support.WRITE,C.c_void_p]
                    lib.record_decode.restype = C.c_uint32
                    try:
                        result, actual, events = support.run(lib,0x200,0,[0]*9,word_reads=[0x100,0x100,0x1a00],byte7_reads=[0,128])
                        self.assertEqual((result,actual[7]),(0,expected))
                        self.assertNotEqual(actual[7],132)
                        word_events = [e[3] for e in events if e[:3] == ('r',0x1004,4)]
                        self.assertEqual(word_events, [0x100,0x100] if name == 'cache-read' else [0x100,0x100,0x1a00])
                    finally:
                        kernel = C.WinDLL('kernel32', use_last_error=True); kernel.FreeLibrary.argtypes = [C.c_void_p]
                        if not kernel.FreeLibrary(lib._handle): raise OSError('FreeLibrary failed')


if __name__ == '__main__': unittest.main()
