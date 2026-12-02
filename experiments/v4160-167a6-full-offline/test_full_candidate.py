"""Compile the whole candidate and compare it to the bounded BIN CPU."""
import ctypes as C
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import test_full_execution as f
import test_existing_candidates as tools

READ = C.CFUNCTYPE(C.c_uint32, C.c_void_p, C.c_uint32, C.c_uint)
WRITE = C.CFUNCTYPE(None, C.c_void_p, C.c_uint32, C.c_uint, C.c_uint32)
CALL = C.CFUNCTYPE(None, C.c_void_p, C.c_uint32, C.c_uint32, C.c_uint32)
class Ops(C.Structure):
    _fields_ = [('ctx', C.c_void_p), ('read', READ), ('write', WRITE), ('call', CALL)]


def build(tmp, mode, opt, mutant=None):
    source = Path(__file__).with_name('full_candidate.c').read_text()
    if mutant:
        old, new = {
            'truncate': ('if (key == event) {', 'if (key == (uint8_t)event) {'),
            'ninth': ('(high & 1u) << 8', '1u << 8'),
            'ninth_zero': ('(high & 1u) << 8', '0u << 8'),
        }[mutant]
        if source.count(old) != 1:
            raise ValueError('mutant anchor')
        source = source.replace(old, new)
    unit = tmp / ('candidate.cpp' if mode == 'c++17' else 'candidate.c')
    unit.write_text(source)
    env = os.environ.copy()
    vc, sdk, ver = tools.VC, tools.SDK, tools.VER
    env['INCLUDE'] = os.pathsep.join(str(x) for x in (vc/'include', sdk/'Include'/ver/'ucrt', sdk/'Include'/ver/'shared', sdk/'Include'/ver/'um'))
    env['LIB'] = os.pathsep.join(str(x) for x in (vc/'lib/x64', sdk/'Lib'/ver/'ucrt/x64', sdk/'Lib'/ver/'um/x64'))
    env['PATH'] = str(vc/'bin/Hostx64/x64') + os.pathsep + env.get('PATH', '')
    dll = tmp/'candidate.dll'
    subprocess.run([str(tools.CL), '/nologo', '/LD', '/W4', '/WX', '/std:'+mode,
                    '/Od' if opt == 'O0' else '/O2', str(unit), '/link', '/OUT:'+str(dll)],
                   cwd=tmp, env=env, check=True, capture_output=True)
    return C.CDLL(str(dll))


def world(high, zero, direct=False):
    w = f.World(high)
    if direct:
        f.put(w.mem, f.GP+100, f.C)
        f.put(w.mem, f.GP+104, f.C)
    if zero:
        for base in (f.B, f.C):
            for i in range(1, 36):
                w.mem[base+i*7], w.mem[base+i*7+1] = 0, high
    return w


def compare(lib, event, high, zero=False, direct=False):
    expected, actual = world(high, zero, direct), world(high, zero, direct)
    code = f.first.BIN.read_bytes()[f.START-0x8000:f.END-0x8000]
    cpu = f.CPU(code, expected, event)
    cpu.run()
    errors = []
    def safe(fn, fallback=None):
        def invoke(*args):
            try: return fn(*args)
            except Exception as exc:
                errors.append(exc)
                return fallback
        return invoke
    read = READ(safe(lambda ctx, addr, size: actual.read(addr, size), 0))
    write = WRITE(safe(lambda ctx, addr, size, value: actual.write(addr, size, value)))
    call = CALL(safe(lambda ctx, target, a, b: actual.call(target, *((a,) if target == 0x155d0 else (a, b)))))
    ops = Ops(None, read, write, call)
    lib.full_candidate.argtypes = [C.c_uint32, C.c_uint32, C.c_uint32, C.POINTER(Ops)]
    lib.full_candidate.restype = None
    lib.full_candidate(event, f.GP, f.SP, C.byref(ops))
    if errors: raise errors[0]
    return (expected.events, expected.mem), (actual.events, actual.mem), cpu


class FullCandidate(unittest.TestCase):
    def test_compiled_differential_and_mutants(self):
        f.first.original()  # full image identity check
        for mode in ('c11', 'c++17'):
            for opt in ('O0', 'O2'):
                for mutant in (None, 'truncate', 'ninth', 'ninth_zero'):
                    with self.subTest(mode=mode, opt=opt, mutant=mutant), tempfile.TemporaryDirectory() as d:
                        lib = build(Path(d), mode, opt, mutant)
                        try:
                            if mutant:
                                event, high = (261, 2) if mutant == 'truncate' else (5, 2)
                                if mutant == 'ninth_zero':
                                    event, high = 261, 3
                                expected, actual, cpu = compare(lib, event, high, direct=mutant == 'ninth_zero')
                                if mutant == 'ninth_zero':
                                    self.assertIn(('call', 0x1798a, 0, 1), expected[0])
                                self.assertNotEqual(actual, expected)
                            else:
                                for high, enabled in ((1, False), (3, True), (0x81, False), (0x83, True)):
                                    expected, actual, cpu = compare(lib, 261, high, direct=True)
                                    self.assertEqual(actual, expected, (mode, opt, high))
                                    calls = [x for x in expected[0] if x[:2] == ('call', 0x1798a)]
                                    self.assertEqual(calls, [('call', 0x1798a, t, i)
                                                             for i in (1, 2, 35) for t in (0, 1)] if enabled else [])
                                for event in (0, 5, 261, 517, 0x80000005, 0xffffffff):
                                    for high in (0, 1, 2, 3, 0x82, 0x83, 0xff):
                                        expected, actual, cpu = compare(lib, event, high, event == 0)
                                        self.assertEqual(actual, expected, (mode, opt, event, high))
                                        self.assertEqual(cpu.return_target, 0x12340000)
                                        self.assertEqual(cpu.r[2], f.SP)
                                        if event == 0 and high == 2:
                                            calls = [x for x in expected[0] if x[:2] == ('call', 0x1798a)]
                                            self.assertEqual(len(calls), 70)
                                        if event == 5 and high == 2:
                                            self.assertIn(('write', f.GP+100, 4, f.C), expected[0])
                                            self.assertIn(('write', f.GP+104, 4, f.C), expected[0])
                        finally:
                            tools.unload(lib)

if __name__ == '__main__': unittest.main()
