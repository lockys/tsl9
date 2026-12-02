"""Host-only differential test of the two existing callback candidates."""
import ctypes as C
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
FIRST = ROOT / 'experiments/v4160-167a6-first-loop-candidate'
DUAL = ROOT / 'experiments/v4160-167a6-dual-table-candidate'
VC = Path(r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC\14.44.35207')
SDK = Path(r'C:\Program Files (x86)\Windows Kits\10')
VER = '10.0.26100.0'
CL = VC / 'bin/Hostx64/x64/cl.exe'

def oracle(folder):
    spec = importlib.util.spec_from_file_location(folder.name.replace('-', '_'), folder / 'verify.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.model

SNAP1 = C.CFUNCTYPE(C.c_void_p, C.c_void_p)
SNAP2 = C.CFUNCTYPE(C.c_void_p, C.c_void_p, C.c_uint)
READ = C.CFUNCTYPE(C.c_uint8, C.c_void_p, C.c_void_p, C.c_uint)
DISP1 = C.CFUNCTYPE(None, C.c_void_p, C.c_uint8)
DISP2 = C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint)
class Ops1(C.Structure):
    _fields_ = [('snapshot', SNAP1), ('read', READ), ('dispatch', DISP1)]
class Ops2(C.Structure):
    _fields_ = [('context', C.c_void_p), ('snapshot', SNAP2), ('read', READ), ('dispatch', DISP2)]

class World:
    def __init__(self, dual, event, wrap, high=3):
        self.dual, self.event, self.high = dual, event, high
        self.bases = [0xfffffff9 if wrap else 0x1000, 0x2000, 0x3000]
        self.slots = [1, 2] if dual else [1]
        self.mem = {}
        self.trace = []
        for base in self.bases:
            for off in range(256):
                self.mem[(base + off) & 0xffffffff] = 0
        if dual:
            for base in self.bases:
                for off in (7, 14, 245):
                    self.put(base, off, 5); self.put(base, off + 1, high)
        else:
            for base in self.bases:
                for off in (0, 2, 252):
                    self.put(base, off, 7); self.put(base, off + 1, 0x80 + off // 2)
        self.slots[0] = 0
    def put(self, base, off, value):
        self.mem[(base + off) & 0xffffffff] = value & 255
    def snap(self, table=0):
        base = self.bases[self.slots[table]]
        self.trace.append(('slot', table, base))
        return base
    def read(self, base, off):
        addr = (base + off) & 0xffffffff
        value = self.mem[addr]
        self.trace.append(('read', addr, value))
        if base == self.bases[0] and off == (7 if self.dual else 0):
            self.slots[0] = 1
            self.trace.append(('write-slot', 0, self.bases[1]))
            if not self.dual:
                self.put(base, 1, 0xfe)
                self.trace.append(('write', (base + 1) & 0xffffffff, 0xfe))
        if self.dual and base == self.bases[0] and off == 8:
            self.put(base, off, 0)
            self.trace.append(('write', addr, 0))
        return value
    def dispatch(self, *args):
        self.trace.append(('call',) + args)
        if self.dual and args == (0, 1):
            self.slots[1] = 1
            self.trace.append(('write-slot', 1, self.bases[1]))
            self.put(self.bases[1], 15, self.high)
            self.trace.append(('write', (self.bases[1] + 15) & 0xffffffff, self.high))
        elif not self.dual and args == (0xfe,):
            self.slots[0] = 2
            self.trace.append(('write-slot', 0, self.bases[2]))
            self.put(self.bases[2], 3, 0xee)
            self.trace.append(('write', (self.bases[2] + 3) & 0xffffffff, 0xee))

def build(tmp, folder, mode, mutant=False):
    source = (folder / 'candidate.c').read_text()
    if mutant:
        original, replacement = {
            'truncated-event': ('(uint32_t)key == event', 'key == (uint8_t)event'),
            'fixed-ninth': ('((uint32_t)(high & 1u) << 8)', '(1u << 8)'),
            'extra-high': ('(high & 1u)', '(high & ~2u)'),
        }[mutant]
        if source.count(original) != 1:
            raise ValueError('mutant anchor changed')
        source = source.replace(original, replacement)
    # The unchanged actual source is included verbatim in a temporary translation unit.
    dual = folder == DUAL
    wrapper = ('\n#ifdef __cplusplus\nextern "C"\n#endif\n'
               '__declspec(dllexport) void run(uint32_t event, void *ctx, const void *ops) { ' +
               ('(void)ctx; v4160_dual_table(event, (const dual_table_ops *)ops);' if dual else
                'first_loop_167a6(event, ctx, (const struct first_loop_callbacks *)ops);') + ' }\n')
    suffix = '.cpp' if mode == 'c++17' else '.c'
    unit = tmp / ('unit' + suffix)
    unit.write_text(source + wrapper)
    env = os.environ.copy()
    env['INCLUDE'] = os.pathsep.join(str(x) for x in (VC / 'include', SDK / 'Include' / VER / 'ucrt', SDK / 'Include' / VER / 'shared', SDK / 'Include' / VER / 'um'))
    env['LIB'] = os.pathsep.join(str(x) for x in (VC / 'lib/x64', SDK / 'Lib' / VER / 'ucrt/x64', SDK / 'Lib' / VER / 'um/x64'))
    env['PATH'] = str(VC / 'bin/Hostx64/x64') + os.pathsep + env.get('PATH', '')
    dll = tmp / 'test.dll'
    cmd = [str(CL), '/nologo', '/LD', '/W4', '/WX', '/std:' + mode, '/I' + str(folder), str(unit), '/link', '/OUT:' + str(dll)]
    subprocess.run(cmd, cwd=tmp, env=env, check=True, capture_output=True)
    return C.CDLL(str(dll))

def unload(lib):
    import _ctypes
    _ctypes.FreeLibrary(lib._handle)

def run_c(lib, w):
    lib.run.argtypes = [C.c_uint32, C.c_void_p, C.c_void_p]
    lib.run.restype = None
    read = READ(lambda ctx, p, off: w.read(p, off))
    if w.dual:
        snap = SNAP2(lambda ctx, table: w.snap(table))
        dispatch = DISP2(lambda ctx, table, index: w.dispatch(table, index))
        ops = Ops2(None, snap, read, dispatch)
    else:
        snap = SNAP1(lambda ctx: w.snap())
        dispatch = DISP1(lambda ctx, value: w.dispatch(value))
        ops = Ops1(snap, read, dispatch)
    lib.run(w.event, None, C.byref(ops))

def run_model(w):
    model = oracle(DUAL if w.dual else FIRST)
    model(w.event, w.snap, w.read, w.dispatch)

def result(w):
    return w.trace, w.slots, w.mem

class CandidateTests(unittest.TestCase):
    def compare(self, lib, dual, event, wrap, high=3):
        expected, actual = World(dual, event, wrap, high), World(dual, event, wrap, high)
        run_model(expected); run_c(lib, actual)
        return result(expected), result(actual)

    def test_differential(self):
        for folder in (FIRST, DUAL):
            for mode in ('c11', 'c++17'):
                with self.subTest(folder=folder.name, mode=mode), tempfile.TemporaryDirectory() as d:
                    lib = build(Path(d), folder, mode)
                    for wrap in (False, True):
                        for high in ((2, 3, 0x82, 0x83) if folder == DUAL else (3,)):
                            for event in ((0, 5, 261, 517, 0x8005, 0x8105, 0xffffffff) if folder == DUAL else (0, 7, 263, 0xffffffff)):
                                expected, actual = self.compare(lib, folder == DUAL, event, wrap, high)
                                self.assertEqual(actual, expected, (folder.name, mode, event, wrap, high))
                    unload(lib)
    def test_compiled_mutant_is_detected(self):
        cases = ((FIRST, 'truncated-event', 263, 3),
                 (DUAL, 'fixed-ninth', 5, 2),
                 (DUAL, 'extra-high', 5, 0x82),
                 (DUAL, 'extra-high', 261, 0x83))
        for mode in ('c11', 'c++17'):
            for folder, mutant, event, high in cases:
                with self.subTest(mode=mode, mutant=mutant, high=high), tempfile.TemporaryDirectory() as d:
                    lib = build(Path(d), folder, mode, mutant=mutant)
                    expected, actual = self.compare(lib, folder == DUAL, event, True, high)
                    self.assertNotEqual(actual, expected)
                    expected_calls = [x for x in expected[0] if x[0] == 'call']
                    actual_calls = [x for x in actual[0] if x[0] == 'call']
                    if mutant == 'truncated-event':
                        self.assertFalse(expected_calls)
                        self.assertTrue(actual_calls)
                    else:
                        self.assertTrue(expected_calls)
                        self.assertFalse(actual_calls)
                    unload(lib)

if __name__ == '__main__':
    unittest.main()
