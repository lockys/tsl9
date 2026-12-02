"""Compile C11/C++17 projections and compare to the pinned BIN interpreter."""
import ctypes
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

import writer_b364 as w

HERE = Path(__file__).resolve().parent
VCVARS = Path(r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat')
U = ctypes.c_uint32
READ = ctypes.CFUNCTYPE(ctypes.c_uint8, ctypes.c_void_p, U)
WRITE = ctypes.CFUNCTYPE(None, ctypes.c_void_p, U, ctypes.c_uint8)


def exercise(dll, memory, a0, ra):
    mem, events, errors = dict(memory), [], []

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

    fn = dll.writer_b364
    fn.argtypes = [U, U, READ, WRITE, ctypes.c_void_p]
    fn.restype = U
    pc = fn(a0, ra, read8, write8, None)
    if errors:
        raise errors[0]
    return mem, events, pc


def byte_events(trace):
    # Expand each abstract halfword event in little-endian order, without
    # claiming that these callbacks represent physical hardware transactions.
    return [(kind, (addr + i) & w.MASK, (value >> (8 * i)) & 255)
            for kind, addr, size, value in trace for i in range(size)]


class WriterC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code = w.inspect(w.BIN.read_bytes())
        cls.tmp = tempfile.TemporaryDirectory(prefix='writer-b364-c-')
        folder = Path(cls.tmp.name)
        source = (HERE / 'writer_b364.c').read_text(encoding='utf-8')
        mutations = {
            'b6': ('b6 >> 6', 'b6 >> 5'),
            'b7': ('b7 << 2', 'b7 << 1'),
            'b8': ('b8 & 1u', 'b8 & 2u'),
            'return': ('ra & ~UINT32_C(1)', 'ra'),
        }
        variants = {'base': source}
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
                    cmd = ['cc' if lang == 'c' else 'c++', '-x', 'c' if lang == 'c' else 'c++',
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

    def compare(self, memory, a0, ra):
        result = w.run(self.code, memory, a0, ra)
        self.assertEqual(result, w.oracle(memory, a0, ra))
        expected = result['memory'], byte_events(result['trace']), result['pc']
        for lang in ('c', 'cpp'):
            self.assertEqual(exercise(self.dlls[lang, 'base'], memory, a0, ra), expected,
                             (lang, a0, ra, memory))
        return expected

    def test_byte_combinations(self):
        a0 = 0x1000
        for b7 in range(256):
            for b6 in (0, 63, 64, 127, 128, 191, 192, 255):
                for b8 in (0, 1, 254, 255):
                    value = (b6 >> 6) | (b7 << 2) | ((b8 & 1) << 10)
                    for old in (value, value ^ 0x100, 0xffff):
                        mem = {a0+6: b6, a0+7: b7, a0+8: b8,
                               w.DEST: old & 255, w.DEST+1: old >> 8}
                        self.compare(mem, a0, 0x1235)

    def test_alias_wrap(self):
        for a0 in (w.DEST-8, w.DEST-7, w.DEST-6, w.DEST-5,
                   0xfffffff8, 0xfffffff9, 0xfffffffa, 0xffffffff):
            for seed in (0, 1, 127, 255):
                mem = {w.DEST: seed, w.DEST+1: seed ^ 255}
                for i in (6, 7, 8):
                    mem[(a0+i) & w.MASK] = (seed + i*31) & 255
                self.compare(mem, a0, 0xffffffff)
        # Equal aliases: b6 and b7 overlap destination bytes.
        self.compare({w.DEST: 0, w.DEST+1: 0, w.DEST+2: 0}, w.DEST-6, 0x1234)

    def test_mutant_witnesses(self):
        a0 = 0x1000
        witnesses = {'b6': (64, 0, 0, 0, 0x1234),
                     'b7': (0, 1, 0, 0, 0x1234),
                     'b8': (0, 0, 1, 0, 0x1234),
                     'return': (0, 0, 0, 0, 0x1235)}
        for name, (b6, b7, b8, old, ra) in witnesses.items():
            mem = {a0+6: b6, a0+7: b7, a0+8: b8,
                   w.DEST: old & 255, w.DEST+1: old >> 8}
            expected = self.compare(mem, a0, ra)
            for lang in ('c', 'cpp'):
                with self.subTest(lang=lang, mutant=name):
                    self.assertNotEqual(exercise(self.dlls[lang, name], mem, a0, ra), expected)


if __name__ == '__main__':
    unittest.main()
