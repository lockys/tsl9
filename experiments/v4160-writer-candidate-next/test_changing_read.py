#!/usr/bin/env python3
"""Synthetic changing port read distinguishes the original reread from a mutant."""
import ctypes as C
import hashlib
from unittest import mock
from pathlib import Path
import subprocess
import tempfile
import unittest
import test_mutants as m

w = m.w
HERE = Path(__file__).resolve().parent

class ChangingRead(unittest.TestCase):
    def test_reread_value_changes_final_write(self):
        image = m.base.BIN.read_bytes()
        self.assertEqual(hashlib.sha256(image).hexdigest(), m.base.SHA)
        rows = [w.b.decode_contract(image), w.n.contract(image), w.r.contract(image), w.t.contract(image), w.p.contract(image)]
        source = (HERE / 'candidate.c').read_text(encoding='ascii')
        old, new = m.MUTATIONS['reread']
        self.assertEqual(source.count(old), 1)
        for cpp in (False, True):
            for mutant in (False, True):
                with self.subTest(cpp=cpp, mutant=mutant), tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
                    folder = Path(tmp)
                    src, dll, cmd = folder/'case.c', folder/'case.dll', folder/'build.cmd'
                    src.write_text(source.replace(old,new) if mutant else source, encoding='ascii')
                    flags = '/TP /std:c++17' if cpp else '/TC /std:c11'
                    cmd.write_text('@echo off\ncall "' + w.t.VCVARS + '" >nul && cl /nologo /LD /W4 /WX /O2 ' + flags + ' "' + str(src) + '" /Fe:"' + str(dll) + '" /Fo:"' + str(folder/'case.obj') + '" /link /INCREMENTAL:NO\nexit /b %errorlevel%\n', encoding='ascii')
                    subprocess.run(['cmd.exe','/d','/c',str(cmd)], cwd=tmp, check=True)
                    lib = C.CDLL(str(dll))
                    lib.writer_candidate.argtypes = [C.c_uint32,C.c_uint32,C.c_uint32,w.n.READ,w.n.WRITE,C.c_void_p,C.POINTER(C.c_uint32)]
                    lib.writer_candidate.restype = None
                    try:
                        initial = {0x2000+i:(i*17+3)&255 for i in range(24)}
                        initial[0x2008] = 0
                        mem = w.n.Memory(initial)
                        status_reads, port_reads = [], []
                        @w.n.READ
                        def read(_ctx, addr, size):
                            if addr == 0x1008 and size == 4:
                                status_reads.append(addr)
                                mem.trace.append(('R',addr,size,1<<26))
                                return 1<<26
                            if addr == 0x1184 and size == 4:
                                port_reads.append(addr)
                                value = 0 if len(port_reads) == 1 else 0x20
                                mem.trace.append(('R',addr,size,value))
                                return value
                            return mem.read(addr,size)
                        @w.n.WRITE
                        def write(_ctx, addr, size, value):
                            mem.write(addr,size,value)
                        out = (C.c_uint32*7)()
                        lib.writer_candidate(0x1000,0x2000,0x12345678,read,write,None,out)
                        port_trace = [e for e in mem.trace if e[1] == 0x1184]
                        self.assertEqual(status_reads,[0x1008])
                        if not mutant:
                            class ScriptMemory(w.n.Memory):
                                def __init__(self, values):
                                    super().__init__(values)
                                    self.port_count = 0
                                def read(self, addr, size):
                                    if addr == 0x1184 and size == 4:
                                        self.port_count += 1
                                        value = 0 if self.port_count == 1 else 0x20
                                        self.trace.append(('R', addr, size, value))
                                        return value
                                    return super().read(addr, size)
                            with mock.patch.object(w.n, 'Memory', ScriptMemory):
                                expected = w.execute(rows,None,0x1000,0x2000,(1<<26,),initial,0x12345678)
                            self.assertEqual((tuple(out),mem.trace,mem.data),(expected[1],expected[2],expected[3]))
                        if mutant:
                            self.assertEqual(port_trace,[('R',0x1184,4,0),('W',0x1184,4,0),('W',0x1184,4,0x0d)])
                            self.assertEqual([mem.data[0x1184+i] for i in range(4)],[0x0d,0,0,0])
                        else:
                            self.assertEqual(port_trace,[('R',0x1184,4,0),('W',0x1184,4,0),('R',0x1184,4,0x20),('W',0x1184,4,0x2d)])
                            self.assertEqual([mem.data[0x1184+i] for i in range(4)],[0x2d,0,0,0])
                    finally:
                        kernel = C.WinDLL('kernel32', use_last_error=True)
                        kernel.FreeLibrary.argtypes = [C.c_void_p]
                        if not kernel.FreeLibrary(lib._handle):
                            raise OSError('FreeLibrary failed')

if __name__ == '__main__':
    unittest.main()
