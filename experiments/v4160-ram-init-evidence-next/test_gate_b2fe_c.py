"""Compile the diagnostic projection and compare it to the pinned interpreter."""
import ctypes
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

import gate_b2fe as gate

HERE = Path(__file__).resolve().parent
VCVARS = Path(r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat')
U = ctypes.c_uint32
READ = ctypes.CFUNCTYPE(ctypes.c_uint8, ctypes.c_void_p, U)
WRITE = ctypes.CFUNCTYPE(None, ctypes.c_void_p, U, ctypes.c_uint8)


def exercise(dll, memory, gp, a0, ra):
    mem = dict(memory)
    events = []
    errors = []

    @READ
    def read8(_, addr):
        try:
            value = mem[addr]
            events.append(('read', addr, value))
            return value
        except Exception as exc:
            errors.append(exc)
            return 0

    @WRITE
    def write8(_, addr, value):
        events.append(('write', addr, value))
        mem[addr] = value

    fn = dll.gate_b2fe
    fn.argtypes = [U, U, U, READ, WRITE, ctypes.c_void_p, ctypes.POINTER(U)]
    fn.restype = U
    site = U()
    pc = fn(gp, a0, ra, read8, write8, None, ctypes.byref(site))
    if errors:
        raise errors[0]
    return mem, events, pc, site.value or None, ra


class GateC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code = gate.inspect(gate.BIN.read_bytes())
        cls.tmp = tempfile.TemporaryDirectory(prefix='gate-b2fe-c-')
        folder = Path(cls.tmp.name)
        source = (HERE / 'gate_b2fe.c').read_text(encoding='utf-8')
        variants = {'base': source}
        mutations = {
            'flag': ('state == 4u));', 'state != 4u));'),
            'increment': ('(uint8_t)(state + 1u)', '(uint8_t)(state + 2u)'),
            'return': ('ra & ~UINT32_C(1)', 'ra'),
            'edge': ('k == 4u && state == 4u', 'k == 4u && state != 4u'),
        }
        for name, (old, new) in mutations.items():
            if source.count(old) != 1:
                raise ValueError('mutation anchor: ' + name)
            variants[name] = source.replace(old, new)
        cls.dlls = {}
        for lang in ('c', 'cpp'):
            for name, text in variants.items():
                src = folder / (lang + name + '.c')
                dll = folder / (lang + name + ('.dll' if os.name == 'nt' else '.so'))
                src.write_text(text, encoding='utf-8')
                if os.name == 'nt':
                    batch = folder / 'build.cmd'
                    flags = '/TC /std:c11' if lang == 'c' else '/TP /std:c++17'
                    batch.write_text('@call "' + str(VCVARS) + '" >nul\n@if errorlevel 1 exit /b 1\n@cl /nologo /W4 /WX /LD ' + flags + ' "' + str(src) + '" /Fe:"' + str(dll) + '"\n@exit /b %errorlevel%\n', encoding='utf-8')
                    cmd = ['cmd.exe', '/d', '/c', str(batch)]
                else:
                    cmd = ['cc' if lang == 'c' else 'c++', '-x', lang if lang == 'c' else 'c++',
                           '-std=c11' if lang == 'c' else '-std=c++17', '-Wall', '-Wextra', '-Werror',
                           '-shared', '-fPIC', str(src), '-o', str(dll)]
                subprocess.run(cmd, cwd=folder, check=True, stdout=subprocess.DEVNULL)
                cls.dlls[lang, name] = ctypes.CDLL(str(dll))

    @classmethod
    def tearDownClass(cls):
        if os.name == 'nt':
            for dll in cls.dlls.values():
                ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(dll._handle))
        cls.dlls.clear()
        for attempt in range(10):
            try:
                cls.tmp.cleanup()
                break
            except PermissionError:
                if attempt == 9:
                    raise
                time.sleep(.2)

    def test_exhaustive_alias_wrap_and_trace(self):
        # Each alias has a single physically shared value; flag is initialized first.
        for gp, a0 in ((0x20004000, 0x20005000), (0xffffff80, 0xfffffffd),
                       (0xffffff80, (0xffffff80 + 199 - 3) & gate.MASK),
                       (0xffffff80, (0xffffff80 + 352 - 3) & gate.MASK)):
            ka, sa, flag = (a0 + 3) & gate.MASK, (gp + 199) & gate.MASK, (gp + 352) & gate.MASK
            for raw in range(256):
                for state in range(256):
                    if ka == sa and raw != state:
                        continue
                    memory = {flag: 0xa7, ka: raw, sa: state}
                    ra = 0xffffffff
                    want = gate.run(self.code, memory, gp, a0, ra)
                    for lang in ('c', 'cpp'):
                        self.assertEqual(exercise(self.dlls[lang, 'base'], memory, gp, a0, ra),
                                         want, (lang, gp, a0, raw, state))

    def test_mutant_witnesses_and_even_ra(self):
        gp, a0 = 0x1000, 0x2000
        witnesses = {'flag': (0, 4, 0x1234), 'increment': (5, 255, 0x1234),
                     'return': (5, 4, 0x1235), 'edge': (4, 4, 0x1234)}
        for name, (raw, state, ra) in witnesses.items():
            memory = {a0 + 3: raw, gp + 199: state, gp + 352: 0xa7}
            want = gate.run(self.code, memory, gp, a0, ra)
            for lang in ('c', 'cpp'):
                with self.subTest(lang=lang, mutant=name):
                    self.assertEqual(exercise(self.dlls[lang, 'base'], memory, gp, a0, ra), want)
                    self.assertNotEqual(exercise(self.dlls[lang, name], memory, gp, a0, ra), want)


if __name__ == '__main__':
    unittest.main()
