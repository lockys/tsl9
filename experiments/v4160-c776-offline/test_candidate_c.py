"""Compare a callback C projection with the pinned bounded instruction decoder.

No real provider, ABI, traps, asynchronous faults, MMIO or device is modeled.
"""
import ctypes as C
from pathlib import Path
import random
import subprocess
import tempfile
import time
import unittest

import check
import rv32_slice
from test_projection import Memory

HERE = Path(__file__).resolve().parent
READ = C.CFUNCTYPE(C.c_uint32, C.c_void_p, C.c_uint32)
WRITE = C.CFUNCTYPE(None, C.c_void_p, C.c_uint32, C.c_uint32)
REGS = C.c_uint32 * 32
MASK = 0xffffffff
VC = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'


class RetryingTempDirectory(tempfile.TemporaryDirectory):
    def cleanup(self):
        for attempt in range(20):
            try: return super().cleanup()
            except PermissionError:
                if attempt == 19: raise
                time.sleep(0.1)


def build(tmp, cpp, source=None):
    dll = Path(tmp) / ('candidate_cpp.dll' if cpp else 'candidate_c.dll')
    batch = Path(tmp) / ('build_cpp.cmd' if cpp else 'build_c.cmd')
    flags = '/TP /std:c++17' if cpp else '/TC /std:c11'
    source = source if source is not None else HERE / 'candidate.c'
    batch.write_text(f'@echo off\ncall "{VC}" >nul && cl /nologo /W4 /WX /LD {flags} "{source}" /link /OUT:"{dll}"\n')
    subprocess.run(['cmd.exe', '/d', '/c', str(batch)], cwd=tmp, check=True)
    lib = C.CDLL(str(dll))
    lib.c776_enter.argtypes = [C.POINTER(C.c_uint32), READ, WRITE, C.c_void_p]
    lib.c776_enter.restype = C.c_uint32
    lib.c776_resume.argtypes = [C.POINTER(C.c_uint32), READ, C.c_void_p]
    lib.c776_resume.restype = C.c_uint32
    return lib


def callbacks(mem):
    errors = []
    @READ
    def read(_ctx, addr):
        if errors: return 0
        try: return mem.read32(addr)
        except Exception as exc:
            errors.append(exc); return 0
    @WRITE
    def write(_ctx, addr, value):
        if errors: return
        try: mem.write32(addr, value)
        except Exception as exc: errors.append(exc)
    return read, write, errors


class Candidate(unittest.TestCase):
    def test_c_and_cpp_against_original_slice(self):
        image = check.IMAGE.read_bytes()
        check.inspect(image)
        code = image[check.START-0x8000:check.START-0x8000+len(check.WINDOW)]
        for cpp in (False, True):
            with self.subTest(cpp=cpp), RetryingTempDirectory() as tmp:
                lib = build(tmp, cpp)
                try:
                    rng = random.Random(0xc776)
                    for sp in (0, 4, 16, 0x40050, 0x20001000, 0xfffffff8):
                        for case in range(32):
                            initial = [rng.getrandbits(32) for _ in range(32)]
                            initial[0], initial[2] = 0, sp
                            target = (0, 1, 2, 0xffffffff)[case] if case < 4 else rng.getrandbits(32)
                            cmem, imem = Memory([(0x4004c, target)]), Memory([(0x4004c, target)])
                            regs = REGS(*initial); read, write, errors = callbacks(cmem)
                            pc = lib.c776_enter(regs, read, write, None)
                            decoded, expected_pc, kind = rv32_slice.execute(code, 0xc776, initial, imem)
                            self.assertEqual(errors, [])
                            self.assertEqual((list(regs), pc, 'jalr', cmem.data, cmem.events),
                                             (decoded, expected_pc, kind, imem.data, imem.events))
                            # Compare both an unchanged return and synthetic provider
                            # replacements; injected effects are not provider execution.
                            returned = decoded[:]
                            if case & 1:
                                for i in range(1, 32): returned[i] = rng.getrandbits(32)
                                returned[2] = rng.choice((decoded[2], 0xfffffffc, 0x1000))
                                saved = rng.getrandbits(32); address = (returned[2] + 12) & MASK
                                cmem.write32(address, saved); imem.write32(address, saved)
                            regs = REGS(*returned)
                            pc = lib.c776_resume(regs, read, None)
                            decoded, expected_pc, kind = rv32_slice.execute(code, 0xc78a, returned, imem)
                            self.assertEqual(errors, [])
                            self.assertEqual((list(regs), pc, 'jump', cmem.data, cmem.events),
                                             (decoded, expected_pc, kind, imem.data, imem.events))
                finally:
                    kernel = C.WinDLL('kernel32', use_last_error=True)
                    kernel.FreeLibrary.argtypes = [C.c_void_p]
                    kernel.FreeLibrary.restype = C.c_int
                    if not kernel.FreeLibrary(lib._handle): raise C.WinError(C.get_last_error())

    def test_compiled_bad_length_is_detected(self):
        image = check.IMAGE.read_bytes(); check.inspect(image)
        code = image[check.START-0x8000:check.START-0x8000+len(check.WINDOW)]
        original = (HERE / 'candidate.c').read_text()
        self.assertEqual(original.count('r[12] = UINT32_C(7);'), 1)
        for cpp in (False, True):
            with self.subTest(cpp=cpp), RetryingTempDirectory() as tmp:
                source = Path(tmp) / 'mutant.c'
                source.write_text(original.replace('r[12] = UINT32_C(7);', 'r[12] = UINT32_C(6);'))
                lib = build(tmp, cpp, source)
                try:
                    initial = [0]*32; initial[2] = 0x1000
                    cmem, imem = Memory([(0x4004c, 0x1235)]), Memory([(0x4004c, 0x1235)])
                    regs = REGS(*initial); read, write, errors = callbacks(cmem)
                    pc = lib.c776_enter(regs, read, write, None)
                    expected, target, kind = rv32_slice.execute(code, 0xc776, initial, imem)
                    self.assertEqual(errors, [])
                    self.assertEqual((pc, kind, cmem.data, cmem.events), (target, 'jalr', imem.data, imem.events))
                    self.assertEqual((regs[12], expected[12]), (6, 7))
                    self.assertNotEqual(list(regs), expected)
                finally:
                    kernel = C.WinDLL('kernel32', use_last_error=True)
                    kernel.FreeLibrary.argtypes = [C.c_void_p]; kernel.FreeLibrary.restype = C.c_int
                    if not kernel.FreeLibrary(lib._handle): raise C.WinError(C.get_last_error())


if __name__ == '__main__': unittest.main()
