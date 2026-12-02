"""Compile the projection in four modes and compare against the pinned interpreter."""
import ctypes as C
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from model import Machine, MissingRead

HERE = Path(__file__).resolve().parent
VCVARS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
U = C.c_uint32
class State(C.Structure):
    pass
READ = C.CFUNCTYPE(C.c_int, C.c_void_p, U, U, C.POINTER(U))
WRITE = C.CFUNCTYPE(C.c_int, C.c_void_p, U, U, U)
PROVIDER = C.CFUNCTYPE(C.c_int, C.c_void_p, C.POINTER(State), C.POINTER(U), C.POINTER(C.c_int))
State._fields_ = [('r', U * 32), ('pc', U), ('ctx', C.c_void_p),
                  ('read', READ), ('write', WRITE), ('provider', PROVIDER)]

class ChangingMachine(Machine):
    def read(self, addr, size):
        if size == 1 and any(e[0] == 'read' for e in self.events):
            self.mem[addr] = 0xa5
        return super().read(addr, size)

def execute_c(lib, m, provider):
    errors = []
    stopped = [False]
    s = State()
    s.r[:] = m.r
    s.pc = m.pc
    def capture(fn):
        def callback(*args):
            try:
                fn(*args)
                return 0
            except BaseException as exc:
                errors.append(exc)
                return 1
        return callback
    @READ
    @capture
    def rd(_, addr, size, out):
        out[0] = m.read(addr, size)
    @WRITE
    @capture
    def wr(_, addr, value, size):
        m.write(addr, value, size)
    @PROVIDER
    @capture
    def call(_, state, target, present):
        m.r[:] = state.contents.r[:]
        m.pc = state.contents.pc
        m.events.append(('call', 0x9124, 0x17bb4))
        try:
            result = provider(m)
        finally:
            state.contents.r[:] = m.r
        present[0] = result is not None
        if result is not None:
            target[0] = result
        stopped[0] = result != 0x17bb4
    s.read, s.write, s.provider = rd, wr, call
    dest, present = U(), C.c_int()
    status = lib.candidate(C.byref(s), C.byref(dest), C.byref(present))
    m.r[:] = s.r[:]
    m.pc = s.pc
    if errors:
        raise errors[0]
    if status:
        raise RuntimeError('candidate failed without callback exception')
    result = dest.value if present.value else None
    if stopped[0]:
        m.pc = result
    else:
        m.events.append(('return', result))
    return result

def snapshot(m, outcome):
    return outcome, m.pc, m.r[:], dict(m.mem), m.events[:]

def run_capture(run):
    try:
        return ('return', run())
    except Exception as exc:
        return ('error', type(exc).__name__, str(exc))

def fixtures():
    def state(gp=0x1000, sp=0x2000, ra=0x33445566):
        r = [0]*32
        r[3], r[2], r[1] = gp, sp, ra
        return r
    def no_call(_):
        raise AssertionError('unexpected provider')
    def live(m):
        if m.r[10:14] != [0x176a0, 0, 100, 0]:
            raise AssertionError('unexpected provider arguments: %r' % m.r[10:14])
        m.r[3], m.r[2] = 0x3000, 0x4000
        return 0x17bb4
    def missing_word(m):
        m.r[2] = 0x4000
        m.mem[0x400c] = 0x12
        return 0x17bb4
    def missing_second(m):
        del m.mem[0x117a]
        return 0x17bb4
    def nonreturn(m):
        m.r[0] = 99
        return 0x1235
    return [
        ('nonzero', Machine, state(), {0x117a: 4}, no_call),
        ('changing-second-read', ChangingMachine, state(), {0x117a: 4}, no_call),
        ('live-gp-sp', Machine, state(), {0x117a: 0, 0x317a: 9, 0x400c: 0x78, 0x400d: 0x56, 0x400e: 0x34, 0x400f: 0x12}, live),
        ('alias-saved-ra', Machine, state(sp=0x117d), {0x117a: 0}, lambda m: 0x17bb4),
        ('none', Machine, state(), {0x117a: 0}, lambda m: None),
        ('nonreturn', Machine, state(), {0x117a: 0}, nonreturn),
        ('wrap', Machine, state(gp=0xfffffe87, sp=0), {1: 0}, lambda m: 0x17bb4),
        ('missing-first', Machine, state(), {}, no_call),
        ('missing-word', Machine, state(), {0x117a: 0}, missing_word),
        ('missing-second', Machine, state(), {0x117a: 0}, missing_second),
    ]

def compile_library(source, output, standard, opt, directory):
    if os.name == 'nt':
        std, lang = ('/std:c11', '/TC') if standard == 'c11' else ('/std:c++17', '/TP')
        obj = output.with_suffix('.obj')
        pdb = output.with_suffix('.pdb')
        cmd = (f'call "{VCVARS}" >nul && cl /nologo {std} {lang} {opt} /LD '
               f'/Fo"{obj}" /Fd"{pdb}" "{source}" /link /OUT:"{output}"')
        # MSVC may start a long-lived helper that inherits its working directory.
        subprocess.run(cmd, shell=True, cwd=tempfile.gettempdir(), check=True)
    else:
        compiler = os.environ.get('CC', 'gcc') if standard == 'c11' else os.environ.get('CXX', 'g++')
        subprocess.run([compiler, '-std=' + standard, opt, '-shared', '-fPIC',
                        '-x', 'c' if standard == 'c11' else 'c++', str(source),
                        '-o', str(output)], cwd=directory, check=True)


def unload(lib):
    if os.name == 'nt':
        kernel = C.WinDLL('kernel32', use_last_error=True)
        kernel.FreeLibrary.argtypes = [C.c_void_p]
        kernel.FreeLibrary.restype = C.c_int
        if not kernel.FreeLibrary(lib._handle):
            raise C.WinError(C.get_last_error())
    else:
        import _ctypes
        _ctypes.dlclose(lib._handle)


class Differential(unittest.TestCase):
    def test_matrix(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            source = (HERE / 'candidate.c').read_text(encoding='utf-8')
            original = '        if (s->read(s->ctx, s->r[3] + 378u, 1, &v)) return 1;\n'
            self.assertEqual(source.count(original), 1, 'mutation target must be unique')
            mutant = directory / 'mutant.c'
            mutant.write_text(source.replace(original, ''), encoding='utf-8')
            for standard in ('c11', 'c++17'):
                for opt in (('/Od', '/O2') if os.name == 'nt' else ('-O0', '-O2')):
                    with self.subTest(standard=standard, opt=opt):
                        suffix = '.dll' if os.name == 'nt' else '.so'
                        out = directory / ('baseline' + suffix)
                        bad = directory / ('mutant' + suffix)
                        compile_library(HERE / 'candidate.c', out, standard, opt, directory)
                        compile_library(mutant, bad, standard, opt, directory)
                        lib = C.CDLL(str(out))
                        try:
                            lib.candidate.argtypes = [C.POINTER(State), C.POINTER(U), C.POINTER(C.c_int)]
                            lib.candidate.restype = C.c_int
                            for name, cls, regs, mem, provider in fixtures():
                                with self.subTest(fixture=name):
                                    py, c = cls(regs, mem), cls(regs, mem)
                                    expected = run_capture(lambda: py.run(provider))
                                    actual = run_capture(lambda: execute_c(lib, c, provider))
                                    self.assertEqual(snapshot(c, actual), snapshot(py, expected))
                            def explode(_):
                                raise RuntimeError('provider callback sentinel')
                            m = Machine([0]*32, {378: 0})
                            with self.assertRaisesRegex(RuntimeError, 'provider callback sentinel'):
                                execute_c(lib, m, explode)
                        finally:
                            unload(lib)
                        faulty = C.CDLL(str(bad))
                        try:
                            faulty.candidate.argtypes = [C.POINTER(State), C.POINTER(U), C.POINTER(C.c_int)]
                            faulty.candidate.restype = C.c_int
                            name, cls, regs, mem, provider = next(f for f in fixtures() if f[0] == 'changing-second-read')
                            py, c = cls(regs, mem), cls(regs, mem)
                            expected = run_capture(lambda: py.run(provider))
                            actual = run_capture(lambda: execute_c(faulty, c, provider))
                            self.assertEqual(py.r[10], 0xa5)
                            self.assertEqual(py.mem[0x117a], 0xa5)
                            self.assertEqual(py.events[-2], ('read', 0x117a, 1, 0xa5))
                            mutant_regs = py.r[:]
                            mutant_regs[10] = 4
                            mutant_mem = dict(py.mem)
                            mutant_mem[0x117a] = 4
                            mutant_events = py.events[:-2] + py.events[-1:]
                            self.assertEqual(snapshot(c, actual),
                                             (expected, py.pc, mutant_regs, mutant_mem, mutant_events))
                            print(f'{standard} {opt}: 10 baseline fixtures and semantic mutant PASS', flush=True)
                        finally:
                            unload(faulty)

if __name__ == '__main__':
    unittest.main()
