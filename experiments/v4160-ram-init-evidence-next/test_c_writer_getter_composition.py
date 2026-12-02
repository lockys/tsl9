"""Host-compiled candidate getters composed with writer projections, not firmware ABI."""
import ctypes
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

import writer_af96 as a
import writer_b364 as b
import test_writer_getter_composition as ref
from test_writer_b364_c import READ, WRITE, U, VCVARS, byte_events

HERE = Path(__file__).resolve().parent
CLANG = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
WRAPPER = r'''
#include "writer_af96.c"
#include "writer_b364.c"
#include "candidate_a.c"
#include "candidate_b.c"
#ifdef __cplusplus
extern "C" {
#endif
volatile unsigned char tsl9_ab72_data;
volatile unsigned short tsl9_b3da_data;
#ifdef _WIN32
#define API __declspec(dllexport)
#else
#define API __attribute__((visibility("default")))
#endif
API unsigned int get_a(void) { return tsl9_ab72(); }
API unsigned int get_b(void) { return tsl9_b3da(); }
API unsigned int target_read(unsigned int i) {
    if (i == 0) return tsl9_ab72_data;
    if (i == 1) return tsl9_b3da_data & 255u;
    return tsl9_b3da_data >> 8;
}
API void target_write(unsigned int i, unsigned int v) {
    if (i == 0) tsl9_ab72_data = (unsigned char)v;
    else if (i == 1) tsl9_b3da_data = (unsigned short)((tsl9_b3da_data & 0xff00u) | v);
    else tsl9_b3da_data = (unsigned short)((tsl9_b3da_data & 255u) | (v << 8));
}
#ifdef __cplusplus
}
#endif
'''
TARGETS = (a.DEST, b.DEST, b.DEST + 1)


def unique_replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('unexpected candidate shape: ' + old)
    result = text.replace(old, new)
    assert result.replace(new, old) == text
    return result


class Composition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ac = a.inspect(ref.DATA)
        cls.bc = b.inspect(ref.DATA)
        cls.gc = {entry: ref.inspect(ref.DATA, entry) for entry in ref.SPECS}
        cls.tmp = tempfile.TemporaryDirectory(prefix='c-getter-')
        folder = Path(cls.tmp.name)
        ca = (HERE.parent / 'v4160-ab72-offline' / 'candidate.c').read_text(encoding='utf-8')
        cb = (HERE.parent / 'v4160-b3da-offline' / 'candidate.c').read_text(encoding='utf-8')
        cls.libs = {}
        for lang in ('c', 'cpp'):
            for opt in (False, True):
                for mutant in ('baseline', 'bad_return', 'transient'):
                    sub = folder / (lang + str(opt) + str(mutant)); sub.mkdir()
                    # Mutants are confined to temporary candidate copies.
                    expected_a = unique_replace(ca, 'return tsl9_ab72_data;', 'unsigned int v = tsl9_ab72_data; if (v == 11u) tsl9_ab72_data = 10u; return v;') if mutant == 'transient' else ca
                    expected_b = unique_replace(cb, 'return tsl9_b3da_data;', 'return tsl9_b3da_data ^ 1u;') if mutant == 'bad_return' else cb
                    (sub / 'candidate_a.c').write_text(expected_a, encoding='utf-8')
                    (sub / 'candidate_b.c').write_text(expected_b, encoding='utf-8')
                    if (sub / 'candidate_a.c').read_text(encoding='utf-8') != expected_a or (sub / 'candidate_b.c').read_text(encoding='utf-8') != expected_b:
                        raise ValueError('candidate copy mismatch')
                    (sub / 'wrapper.c').write_text(WRAPPER, encoding='utf-8')
                    lib = sub / ('test.dll' if os.name == 'nt' else 'test.so')
                    flags = ['-x', 'c' if lang == 'c' else 'c++', '-std=c11' if lang == 'c' else '-std=c++17', '-O2' if opt else '-O0', '-Wall', '-Wextra', '-Werror', '-shared', '-I', str(HERE), str(sub / 'wrapper.c'), '-o', str(lib)]
                    if os.name == 'nt':
                        import subprocess as sp
                        obj = sub / 'wrapper.obj'
                        compile_flags = flags[:-2]
                        compile_flags.remove('-shared')
                        cmdline = sp.list2cmdline([str(CLANG), '--target=x86_64-pc-windows-msvc'] + compile_flags + ['-c', '-o', str(obj)])
                        linker = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\link.exe'
                        linkline = sp.list2cmdline([linker, '/nologo', '/dll', '/noentry', str(obj), '/out:' + str(lib)])
                        batch = sub / 'build.cmd'
                        batch.write_text('@set "PATH=C:\\Program Files (x86)\\Microsoft Visual Studio\\Installer;%PATH%"\n@call "' + str(VCVARS) + '" >nul\n@if errorlevel 1 exit /b 1\n@' + cmdline + '\n@if errorlevel 1 exit /b 1\n@' + linkline + '\n@exit /b %errorlevel%\n', encoding='utf-8')
                        cmd = ['cmd.exe', '/d', '/c', str(batch)]
                    else:
                        cmd = ['cc' if lang == 'c' else 'c++', '-fPIC'] + flags
                    subprocess.run(cmd, cwd=sub, check=True)
                    dll = ctypes.CDLL(str(lib))
                    dll.target_read.argtypes = [U]; dll.target_read.restype = U
                    dll.target_write.argtypes = [U, U]; dll.target_write.restype = None
                    for name in ('get_a', 'get_b'):
                        getattr(dll, name).restype = U
                    dll.writer_af96.argtypes = [U, READ, WRITE, ctypes.c_void_p, ctypes.POINTER(U), ctypes.POINTER(U), ctypes.POINTER(U)]
                    dll.writer_af96.restype = None
                    dll.writer_b364.argtypes = [U, U, READ, WRITE, ctypes.c_void_p]
                    dll.writer_b364.restype = U
                    cls.libs[lang, opt, mutant] = dll

    @classmethod
    def tearDownClass(cls):
        if os.name == 'nt':
            for dll in cls.libs.values():
                ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(dll._handle))
        cls.libs.clear()
        for i in range(10):
            try:
                cls.tmp.cleanup(); break
            except PermissionError:
                if i == 9: raise
                time.sleep(.2)

    def run_sequence(self, dll, memory, sequence):
        mem = dict(memory); events = []; errors = []
        for i, addr in enumerate(TARGETS): dll.target_write(i, mem[addr])
        @READ
        def read(_, addr):
            try:
                value = dll.target_read(TARGETS.index(addr)) if addr in TARGETS else mem[addr]
                events.append(('read', addr, value)); return value
            except Exception as exc:
                errors.append(exc); return 0
        @WRITE
        def write(_, addr, value):
            events.append(('write', addr, value))
            if addr in TARGETS: dll.target_write(TARGETS.index(addr), value)
            else: mem[addr] = value
        observations = []; snapshots = []
        def snapshot():
            state = dict(mem)
            for i, addr in enumerate(TARGETS): state[addr] = dll.target_read(i)
            snapshots.append(state)
        for kind, pointer in sequence:
            if kind == 'a':
                pc, a2, a5 = U(), U(), U()
                dll.writer_af96(pointer, read, write, None, ctypes.byref(pc), ctypes.byref(a2), ctypes.byref(a5))
                pc = pc.value
            else:
                pc = dll.writer_b364(pointer, 0x1235, read, write, None)
            if errors: raise errors[0]
            snapshot()
            va = dll.get_a(); snapshot()
            vb = dll.get_b(); snapshot()
            observations.append((pc, va, vb))
        for i, addr in enumerate(TARGETS): mem[addr] = dll.target_read(i)
        return mem, events, observations, snapshots

    def projected(self, memory, sequence):
        mem = dict(memory); events = []; observations = []; snapshots = []
        for kind, pointer in sequence:
            out = a.run(self.ac, mem, pointer) if kind == 'a' else b.run(self.bc, mem, pointer, 0x1235)
            mem = out['memory']; events.extend(byte_events(out['trace'])); snapshots.append(dict(mem))
            va = ref.getter(self.gc[0xab72], mem, 0x1235)[0]; snapshots.append(dict(mem))
            vb = ref.getter(self.gc[0xb3da], mem, 0x1235)[0]; snapshots.append(dict(mem))
            observations.append((out['pc'], va, vb))
        return mem, events, observations, snapshots

    def compare(self, mem, sequence):
        before = dict(mem); expected = self.projected(mem, sequence)
        for lang in ('c', 'cpp'):
            for opt in (False, True):
                self.assertEqual(self.run_sequence(self.libs[lang, opt, 'baseline'], mem, sequence), expected, (lang, opt, mem, sequence))
        self.assertEqual(mem, before)
        return expected

    def test_byte_equal_changed_and_alias(self):
        for ptr in (0x1000, a.DEST - 3, 0xfffffffd):
            for value in (0, 1, 16, 127, 240, 255):
                for old in (value >> 4, (value >> 4) ^ 1):
                    mem = {a.DEST: old, b.DEST: 0x34, b.DEST+1: 0x12, (ptr+3)&ref.MASK: value, 0x2222: 0xa5}
                    self.compare(mem, [('a', ptr)])

    def test_halfword_equal_changed_alias_and_wrap(self):
        for ptr in (0x1000, b.DEST-8, b.DEST-7, b.DEST-6, b.DEST-5, 0xfffffff9):
            for x, y, z in ((0, 0, 0), (64, 1, 1), (255, 255, 255), (63, 128, 2)):
                val = (x >> 6) | (y << 2) | ((z & 1) << 10)
                for old in (val, val ^ 1):
                    mem = {a.DEST: 7, b.DEST: old & 255, b.DEST+1: old >> 8, 0x2222: 0xa5}
                    for i, v in zip((6, 7, 8), (x, y, z)): mem[(ptr+i)&ref.MASK] = v
                    self.compare(mem, [('b', ptr)])

    def test_interleaved_and_compiled_bad_getter(self):
        mem = {a.DEST: 2, b.DEST: 0x34, b.DEST+1: 0x12, 0x1003: 0xb0, 0x2006: 0xc0, 0x2007: 0x81, 0x2008: 1, 0x2222: 0xa5}
        sequence = [('a', 0x1000), ('b', 0x2000), ('a', 0x1000), ('b', 0x2000)]
        expected = self.compare(mem, sequence)
        self.assertEqual(expected[2][1][1:], (11, 1543))
        for lang in ('c', 'cpp'):
            for opt in (False, True):
                bad = self.run_sequence(self.libs[lang, opt, 'bad_return'], mem, sequence)
                self.assertEqual(bad[:2], expected[:2])
                self.assertEqual(bad[2][1][2], expected[2][1][2] ^ 1)
                self.assertNotEqual(bad, expected)
                self.assertEqual(bad[3], expected[3])

    def test_transient_getter_mutation_is_overwritten(self):
        mem = {a.DEST: 2, b.DEST: 0x34, b.DEST+1: 0x12,
               0x1003: 0xb0, 0x2003: 0xc0, 0x2222: 0xa5}
        sequence = [('a', 0x1000), ('a', 0x2000)]
        expected = self.compare(mem, sequence)
        for lang in ('c', 'cpp'):
            for opt in (False, True):
                bad = self.run_sequence(self.libs[lang, opt, 'transient'], mem, sequence)
                self.assertEqual(bad[0], expected[0])
                self.assertEqual(bad[2], expected[2])
                self.assertEqual(bad[3][0], expected[3][0])
                self.assertEqual((bad[3][1][a.DEST], expected[3][1][a.DEST]), (10, 11))
                self.assertEqual(bad[3][3:], expected[3][3:])
                self.assertNotEqual(bad[3], expected[3])


if __name__ == '__main__': unittest.main()
