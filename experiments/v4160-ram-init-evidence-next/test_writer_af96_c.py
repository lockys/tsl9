"""Differential test of compiled C/C++ against the pinned instruction slice."""
import ctypes
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

import writer_af96 as w

HERE = Path(__file__).resolve().parent
VCVARS = Path(r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat')
U = ctypes.c_uint32
READ = ctypes.CFUNCTYPE(ctypes.c_uint8, ctypes.c_void_p, U)
WRITE = ctypes.CFUNCTYPE(None, ctypes.c_void_p, U, ctypes.c_uint8)


def exercise(dll, memory, s0):
    mem, trace, errors = dict(memory), [], []

    @READ
    def read8(_, address):
        if address not in mem:
            errors.append(address)
            return 0
        value = mem[address]
        trace.append(('read', address, 1, value))
        return value

    @WRITE
    def write8(_, address, value):
        trace.append(('write', address, 1, value))
        mem[address] = value

    fn = dll.writer_af96
    fn.argtypes = [U, READ, WRITE, ctypes.c_void_p, ctypes.POINTER(U), ctypes.POINTER(U), ctypes.POINTER(U)]
    fn.restype = None
    pc, a2, a5 = U(), U(), U()
    fn(s0, read8, write8, None, ctypes.byref(pc), ctypes.byref(a2), ctypes.byref(a5))
    if errors:
        raise KeyError(errors)
    return {'memory': mem, 'trace': trace, 'pc': pc.value, 'a2': a2.value, 'a5': a5.value}


class WriterAf96C(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code = w.inspect(w.BIN.read_bytes())
        cls.tmp = tempfile.TemporaryDirectory(prefix='writer-af96-c-')
        folder = Path(cls.tmp.name)
        source = (HERE / 'writer_af96.c').read_text(encoding='utf-8')
        mutations = {'shift': ('value >>= 4;', 'value >>= 3;'),
                     'branch': ('old == value', 'old != value'),
                     'mask': ('value & 3u', 'value & 7u'),
                     'address': ('s0 + UINT32_C(3)', 's0 + UINT32_C(2)')}
        variants = {'base': source}
        for name, (old, new) in mutations.items():
            if source.count(old) != 1:
                raise ValueError('mutation anchor: ' + name)
            variants[name] = source.replace(old, new)
        cls.dlls = {}
        for lang in ('c', 'cpp'):
            for name, text in variants.items():
                src = folder / (lang + name + '.c')
                lib = folder / (lang + name + ('.dll' if os.name == 'nt' else '.so'))
                src.write_text(text, encoding='utf-8')
                if os.name == 'nt':
                    batch = folder / 'build.cmd'
                    flags = '/TC /std:c11' if lang == 'c' else '/TP /std:c++17'
                    batch.write_text('@call "' + str(VCVARS) + '" >nul\n@if errorlevel 1 exit /b 1\n@cl /nologo /W4 /WX /LD ' + flags + ' "' + str(src) + '" /Fe:"' + str(lib) + '"\n@exit /b %errorlevel%\n', encoding='utf-8')
                    cmd = ['cmd.exe', '/d', '/c', str(batch)]
                else:
                    cmd = ['cc' if lang == 'c' else 'c++', '-x', 'c' if lang == 'c' else 'c++',
                           '-std=c11' if lang == 'c' else '-std=c++17', '-Wall', '-Wextra', '-Werror',
                           '-shared', '-fPIC', str(src), '-o', str(lib)]
                subprocess.run(cmd, cwd=folder, check=True, stdout=subprocess.DEVNULL)
                cls.dlls[lang, name] = ctypes.CDLL(str(lib))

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

    def compare(self, mem, s0):
        expected = w.run(self.code, mem, s0)
        for lang in ('c', 'cpp'):
            self.assertEqual(exercise(self.dlls[lang, 'base'], mem, s0), expected, (lang, s0, mem))
        return expected

    def test_exhaustive(self):
        for byte in range(256):
            for old in range(256):
                self.compare({0x1003: byte, w.DEST: old}, 0x1000)

    def test_alias_and_wrap(self):
        for byte in range(256):
            self.compare({w.DEST: byte}, w.DEST - 3)
        for s0 in (0xfffffffd, 0xfffffffe, 0xffffffff, 0xfffffffc, 0):
            for byte in (0, 0x10, 0x80, 0xff):
                for old in (byte >> 4, 0xff):
                    self.compare({(s0 + 3) & w.MASK: byte, w.DEST: old}, s0)

    def test_mutants(self):
        witnesses = {'shift': (0x10, 0), 'branch': (0, 0),
                     'mask': (0x40, 0), 'address': (0x10, 0)}
        for name, (byte, old) in witnesses.items():
            mem = {0x1002: 0, 0x1003: byte, w.DEST: old}
            expected = self.compare(mem, 0x1000)
            for lang in ('c', 'cpp'):
                with self.subTest(mutant=name, lang=lang):
                    self.assertNotEqual(exercise(self.dlls[lang, name], mem, 0x1000), expected)


if __name__ == '__main__':
    unittest.main()
