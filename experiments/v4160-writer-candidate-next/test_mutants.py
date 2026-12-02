#!/usr/bin/env python3
"""Negative controls compiled from deliberately mutated single-function C."""
import ctypes as C
import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest
import test_candidate as base

w = base.w
HERE = Path(__file__).resolve().parent
MUTATIONS = {
    'cache': (
        '    if (rd(ctx, base + 8u, 4) & (1u << 26)) bank = 0;\n    else if (rd(ctx, base + 8u, 4) & (1u << 27)) bank = 1;\n    else if (rd(ctx, base + 8u, 4) & (1u << 28)) bank = 2;',
        '    uint32_t status = rd(ctx, base + 8u, 4);\n    if (status & (1u << 26)) bank = 0;\n    else if (status & (1u << 27)) bank = 1;\n    else if (status & (1u << 28)) bank = 2;'),
    'order': (
        '        a4 = rd(ctx, input, 4);\n        a2 = rd(ctx, port + 384u, 4);',
        '        a2 = rd(ctx, port + 384u, 4);\n        a4 = rd(ctx, input, 4);'),
    'reread': ('    a2 = rd(ctx, port + 388u, 4);\n    wr(ctx, port + 388u, 4, a4 | a2);',
               '    /* Deliberately omit the second read. */\n    wr(ctx, port + 388u, 4, a4 | a2);'),
}

class Mutants(unittest.TestCase):
    def test_compiled_negative_controls(self):
        image = base.BIN.read_bytes()
        self.assertEqual(hashlib.sha256(image).hexdigest(), base.SHA)
        rows = [w.b.decode_contract(image), w.n.contract(image), w.r.contract(image), w.t.contract(image), w.p.contract(image)]
        original = (HERE / 'candidate.c').read_text(encoding='ascii')
        for name, (old, new) in MUTATIONS.items():
            self.assertEqual(original.count(old), 1, name)
            for cpp in (False, True):
                with self.subTest(mutant=name, cpp=cpp), tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
                    folder = Path(tmp)
                    src, dll, cmd = folder/'mutant.c', folder/'mutant.dll', folder/'build.cmd'
                    src.write_text(original.replace(old, new), encoding='ascii')
                    flags = '/TP /std:c++17' if cpp else '/TC /std:c11'
                    cmd.write_text('@echo off\ncall "' + w.t.VCVARS + '" >nul && cl /nologo /LD /W4 /WX /O2 ' + flags + ' "' + str(src) + '" /Fe:"' + str(dll) + '" /Fo:"' + str(folder/'mutant.obj') + '" /link /INCREMENTAL:NO\nexit /b %errorlevel%\n', encoding='ascii')
                    subprocess.run(['cmd.exe','/d','/c',str(cmd)], cwd=tmp, check=True)
                    lib = C.CDLL(str(dll))
                    lib.writer_candidate.argtypes = [C.c_uint32,C.c_uint32,C.c_uint32,w.n.READ,w.n.WRITE,C.c_void_p,C.POINTER(C.c_uint32)]
                    lib.writer_candidate.restype = None
                    try:
                        base_addr, source, a6 = 0x1000, 0x2000, 0x12345678
                        statuses = (0, 1<<27, 0) if name == 'cache' else (1<<26, 0, 0)
                        memory = {source+i: (i*17+3)&255 for i in range(24)}
                        memory[source+8] = 0
                        expected = w.execute(rows, None, base_addr, source, statuses, memory, a6)
                        mem = w.n.Memory(memory)
                        seen = []
                        @w.n.READ
                        def read(_ctx, addr, size):
                            if addr == base_addr+8 and size == 4:
                                value = statuses[len(seen)] if len(seen) < len(statuses) else 0
                                seen.append(value)
                                mem.trace.append(('R',addr,size,value))
                                return value
                            return mem.read(addr,size)
                        @w.n.WRITE
                        def write(_ctx, addr, size, value):
                            mem.write(addr,size,value)
                        sentinels = tuple(0xabcdef00+i for i in range(7))
                        out = (C.c_uint32*7)(*sentinels)
                        lib.writer_candidate(base_addr,source,a6,read,write,None,out)
                        if name == 'cache':
                            self.assertEqual((out[0],len(seen)),(4,1))
                            self.assertEqual(tuple(out[1:]),sentinels[1:])
                            self.assertEqual(mem.trace,[('R',0x1008,4,0)])
                            self.assertEqual(mem.data,memory)
                            self.assertEqual(expected[1][0],1)
                        elif name == 'order':
                            self.assertEqual(tuple(out),expected[1])
                            self.assertEqual(mem.trace, expected[2][:5]+list(reversed(expected[2][5:7]))+expected[2][7:])
                            self.assertEqual(mem.data,expected[3])
                        else:
                            self.assertEqual(tuple(out),expected[1])
                            self.assertEqual(len(mem.trace),len(expected[2])-1)
                            self.assertEqual(mem.trace,expected[2][:12]+expected[2][13:])
                            self.assertEqual(mem.data,expected[3])
                    finally:
                        kernel = C.WinDLL('kernel32', use_last_error=True)
                        kernel.FreeLibrary.argtypes = [C.c_void_p]
                        if not kernel.FreeLibrary(lib._handle):
                            raise OSError('FreeLibrary failed')

if __name__ == '__main__':
    unittest.main()
