"""Compare compiled C against the pinned-BIN finite composition, offline."""
import ctypes
import random
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
import test_getter_composition as ref

HERE = Path(__file__).resolve().parent
VCVARS = Path(r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat')
U = ctypes.c_uint32
READ = ctypes.CFUNCTYPE(U, ctypes.c_void_p, U)
WRITE = ctypes.CFUNCTYPE(None, ctypes.c_void_p, U, U)
EVENT = ctypes.CFUNCTYPE(None, ctypes.c_void_p, U, U, U, U)
MASK = 0xffffffff


def execute(dll, regs, memory):
    mem = dict(memory); events = []; errors = []
    @READ
    def read(_, addr):
        try: return mem[addr]
        except Exception as exc: errors.append(exc); return 0
    @WRITE
    def write(_, addr, value): mem[addr] = value
    @EVENT
    def event(_, kind, addr, width, value):
        events.append(('write' if kind else 'read', addr, width, value))
    r = (U * 32)(*regs); stop = (U * 3)()
    f = dll.projection
    f.argtypes = [ctypes.POINTER(U), ctypes.c_void_p, READ, WRITE, EVENT, ctypes.POINTER(U)]
    f.restype = None
    f(r, None, read, write, event, stop)
    if errors: raise errors[0]
    return list(r), mem, list(stop), events


def expected(data, regs, mem):
    result, events = ref.compose(data, mem, regs)
    stop = [result['pc'], result['target'], {'call':1, 'indirect':2, 'getter-ret':3}[result['boundary']]]
    return result['registers'], result['memory'], stop, [e for e in events if e[0] in ('read', 'write')]


class Projection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ref.pre.BIN.read_bytes()
        # Validate all three instruction ranges and the complete BIN identity.
        ref.pre.decode(cls.data); ref.decode_getter(cls.data); ref.post.decode(cls.data)
        text = (HERE / 'projection.c').read_text(encoding='utf-8')
        mutations = {
            'jal': ('r[1]=0xab96u;', 'r[1]=0xab97u;'),
            'getter': ('r[10]-801u,1u', 'r[10]-800u,1u'),
            'branch': ('if (r[8]<r[9]) goto call;', 'if (r[8]>r[9]) goto call;'),
        }
        variants = {'base': text}
        for name, (old, new) in mutations.items():
            if text.count(old) != 1: raise ValueError('mutation anchor ' + name)
            variants[name] = text.replace(old, new)
        cls.tmp = tempfile.TemporaryDirectory(prefix='projection-ab7c-')
        folder = Path(cls.tmp.name); cls.dlls = {}
        for lang, flag in [('c', '/TC /std:c11'), ('cpp', '/TP /std:c++17')]:
            for opt in ('/Od', '/O2'):
                for name, source in variants.items():
                    key = (lang, opt, name); stem = lang + opt[1:] + name
                    src = folder / (stem + '.c'); dll = folder / (stem + '.dll'); bat = folder / 'build.cmd'
                    src.write_text(source, encoding='utf-8')
                    bat.write_text('@call "' + str(VCVARS) + '" >nul\n@if errorlevel 1 exit /b 1\n@cl /nologo /W4 /LD ' + flag + ' ' + opt + ' "' + str(src) + '" /Fe:"' + str(dll) + '"\n@exit /b %errorlevel%\n', encoding='utf-8')
                    subprocess.run(['cmd.exe', '/d', '/c', str(bat)], cwd=folder, check=True, stdout=subprocess.DEVNULL)
                    cls.dlls[key] = ctypes.CDLL(str(dll))

    @classmethod
    def tearDownClass(cls):
        for dll in cls.dlls.values(): ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(dll._handle))
        cls.dlls.clear()
        for attempt in range(10):
            try: cls.tmp.cleanup(); break
            except PermissionError:
                if attempt == 9: raise
                time.sleep(.2)

    def test_comparison_and_mutants(self):
        cases = []
        for choice in list(range(256)) + [256, 0x80000000, MASK]:
            for current in (choice & 255, (choice + 1) & 255):
                for value in (0, 1, 255): cases.append((0x1000, choice, current, value, 0x12345679))
        for value in range(256): cases.append((0x1000, 7, 6, value, 0x12345678))
        for sp in ([0,1,4,8,12,15,16,0xfffffff8,MASK] +
                   [(a+i)&MASK for a in (ref.G, ref.A) for i in range(1,13)]):
            for value in (0,1,255):
                for ra in (0,1,0xfffffffe,MASK,0xab96,0xab97): cases.append((sp,42,9,value,ra))
        # Exercise both comparison directions and a getter-neighbor byte for the mutant.
        cases += [(0x1000, 1, 2, 1, 3), (0x1000, 3, 2, 1, 2)]
        caught = {key: False for key in self.dlls if key[2] != 'base'}
        for sp, choice, current, value, ra in cases:
            rng = random.Random(sp ^ choice ^ (value << 9) ^ ra)
            regs = [rng.getrandbits(32) for _ in range(32)]
            regs[0]=0; regs[2]=sp; regs[10]=choice; regs[1]=ra
            mem = {ref.A:current, ref.G:value, (ref.G+1)&MASK: value ^ 255}
            want = expected(self.data, regs, mem)
            for lang in ('c','cpp'):
                for opt in ('/Od','/O2'):
                    self.assertEqual(execute(self.dlls[lang,opt,'base'], regs, mem), want, (lang,opt,sp,choice,current,value,ra))
                    for name in ('jal','getter','branch'):
                        key = (lang,opt,name)
                        if not caught[key] and execute(self.dlls[key], regs, mem) != want: caught[key] = True
        self.assertTrue(all(caught.values()), caught)

if __name__ == '__main__': unittest.main()
