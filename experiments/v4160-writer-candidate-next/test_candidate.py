#!/usr/bin/env python3
"""Compare a single C projection to five bounded original-instruction projections."""
import ctypes as C
import hashlib
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
spec = importlib.util.spec_from_file_location('writer_comp', ROOT / 'experiments/v4160-peripheral-bank-next/full_composition_test.py')
w = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = w
spec.loader.exec_module(w)
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'

class Candidate(unittest.TestCase):
    def test_c_and_cpp(self):
        image = BIN.read_bytes()
        self.assertEqual(hashlib.sha256(image).hexdigest(), SHA)
        rows = [w.b.decode_contract(image), w.n.contract(image), w.r.contract(image), w.t.contract(image), w.p.contract(image)]
        for cpp, opt in ((False, 'Od'), (False, 'O2'), (True, 'Od'), (True, 'O2')):
            with self.subTest(cpp=cpp, opt=opt), tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
                folder = Path(tmp)
                dll, cmd = folder / 'candidate.dll', folder / 'build.cmd'
                flags = '/TP /std:c++17' if cpp else '/TC /std:c11'
                cmd.write_text('@echo off\ncall "' + w.t.VCVARS + '" >nul && cl /nologo /LD /W4 /WX /' + opt + ' ' + flags + ' "' + str(HERE / 'candidate.c') + '" /Fe:"' + str(dll) + '" /Fo:"' + str(folder / 'candidate.obj') + '" /link /INCREMENTAL:NO\nexit /b %errorlevel%\n', encoding='ascii')
                subprocess.run(['cmd.exe','/d','/c',str(cmd)], cwd=tmp, check=True)
                lib = C.CDLL(str(dll))
                lib.writer_candidate.argtypes = [C.c_uint32, C.c_uint32, C.c_uint32, w.n.READ, w.n.WRITE, C.c_void_p, C.POINTER(C.c_uint32)]
                lib.writer_candidate.restype = None
                try:
                    for name, base, source, statuses, initial, a6, bank, _ in w.cases():
                        with self.subTest(cpp=cpp, case=name):
                            expected = w.execute(rows, None, base, source, statuses, initial, a6)
                            mem = w.n.Memory(initial)
                            status_count = {0:1, 1:2, 2:3, 4:3}[bank]
                            seen = []
                            @w.n.READ
                            def read(_ctx, addr, size):
                                if len(seen) < status_count:
                                    value = statuses[len(seen)]
                                    seen.append(value)
                                    mem.trace.append(('R',addr,size,value))
                                    return value
                                return mem.read(addr,size)
                            @w.n.WRITE
                            def write(_ctx, addr, size, value):
                                mem.write(addr,size,value)
                            sentinels = tuple(0xabcdef00 + i for i in range(7))
                            result = (C.c_uint32 * 7)(*sentinels)
                            lib.writer_candidate(base,source,a6,read,write,None,result)
                            if bank == 4:
                                self.assertEqual(tuple(result[1:]), sentinels[1:])
                            actual = (tuple(result[:1]) if bank == 4 else tuple(result), mem.trace, mem.data)
                            self.assertEqual(actual,(expected[1],expected[2],expected[3]))
                finally:
                    kernel = C.WinDLL('kernel32', use_last_error=True)
                    kernel.FreeLibrary.argtypes = [C.c_void_p]
                    if not kernel.FreeLibrary(lib._handle):
                        raise OSError('FreeLibrary failed')

if __name__ == '__main__':
    unittest.main()
