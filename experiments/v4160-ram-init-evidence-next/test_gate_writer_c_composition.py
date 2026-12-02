"""Compiled synthetic composition versus pinned instruction projections and oracle."""
import ctypes
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

import gate_b2fe as gate
import writer_b364 as writer
import test_gate_writer_composition as reference
from test_gate_b2fe_c import READ, WRITE, U, VCVARS
from test_writer_b364_c import byte_events

HERE = Path(__file__).resolve().parent

# The second context permits a deliberate split-RAM mutant. The real wrapper
# always passes the same context to both components.
WRAPPER = r'''
#include "gate_b2fe.c"
#include "writer_b364.c"
#ifdef __cplusplus
extern "C" {
#endif
EXPORT uint32_t composition(uint32_t gp, uint32_t a0, uint32_t ra,
                            gate_read8 read8, gate_write8 write8,
                            void *gate_ctx, void *writer_ctx,
                            uint32_t *site, uint32_t *called)
{
    uint32_t pc = gate_b2fe(gp, a0, ra, read8, write8, gate_ctx, site);
    *called = 0u;
    if (CONDITION) {
        *called = 1u;
        pc = writer_b364(a0, ra, read8, write8, CONTEXT);
    }
    return pc;
}
#ifdef __cplusplus
}
#endif
'''


def exercise(dll, memory, gp, a0, ra, split=False):
    banks = [dict(memory), dict(memory)]
    events, errors = [], []

    @READ
    def read8(ctx, addr):
        try:
            value = banks[int(ctx) - 1][addr]
            events.append(('read', addr, value))
            return value
        except Exception as exc:
            errors.append(exc)
            return 0

    @WRITE
    def write8(ctx, addr, value):
        events.append(('write', addr, value))
        banks[int(ctx) - 1][addr] = value

    fn = dll.composition
    fn.argtypes = [U, U, U, READ, WRITE, ctypes.c_void_p, ctypes.c_void_p,
                   ctypes.POINTER(U), ctypes.POINTER(U)]
    fn.restype = U
    site, called = U(), U()
    pc = fn(gp, a0, ra, read8, write8, 1, 2 if split else 1,
            ctypes.byref(site), ctypes.byref(called))
    if errors:
        raise errors[0]
    return banks[0], events, pc, site.value or None, ra, pc if called.value else None


class CompositionC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = gate.BIN.read_bytes()
        cls.gc, cls.wc = gate.inspect(data), writer.inspect(data)
        for module in (gate, writer):
            for bad in (data[:-1], data[:-1] + bytes([data[-1] ^ 1])):
                with cls._reject_bad_pin():
                    module.inspect(bad)
        cls.tmp = tempfile.TemporaryDirectory(prefix='gate-writer-c-')
        folder = Path(cls.tmp.name)
        cls.dlls = {}
        for lang in ('c', 'cpp'):
            for name, condition, context in (('base', 'pc == 0xb340u && *site == 0u', 'gate_ctx'),
                                              ('pc_only', 'pc == 0xb340u', 'gate_ctx'),
                                              ('unconditional', '1', 'gate_ctx'),
                                              ('split', 'pc == 0xb340u && *site == 0u', 'writer_ctx')):
                # Use both arguments even in variants, keeping warnings fatal.
                text = WRAPPER.replace('CONDITION', condition).replace('CONTEXT', context)
                text = text.replace('    uint32_t pc = gate_b2fe', '    (void)writer_ctx;\n    uint32_t pc = gate_b2fe')
                src = folder / (lang + name + '.c')
                lib = folder / (lang + name + ('.dll' if os.name == 'nt' else '.so'))
                src.write_text(text, encoding='utf-8')
                if os.name == 'nt':
                    batch = folder / 'build.cmd'
                    flags = '/TC /std:c11' if lang == 'c' else '/TP /std:c++17'
                    batch.write_text('@call "' + str(VCVARS) + '" >nul\n@if errorlevel 1 exit /b 1\n@cl /nologo /W4 /WX /LD ' + flags + ' /I"' + str(HERE) + '" "' + str(src) + '" /Fe:"' + str(lib) + '"\n@exit /b %errorlevel%\n', encoding='utf-8')
                    cmd = ['cmd.exe', '/d', '/c', str(batch)]
                else:
                    cmd = ['cc' if lang == 'c' else 'c++', '-x', 'c' if lang == 'c' else 'c++',
                           '-std=c11' if lang == 'c' else '-std=c++17', '-Wall', '-Wextra', '-Werror',
                           '-shared', '-fPIC', '-I', str(HERE), str(src), '-o', str(lib)]
                subprocess.run(cmd, cwd=folder, check=True, stdout=subprocess.DEVNULL)
                cls.dlls[lang, name] = ctypes.CDLL(str(lib))

    @staticmethod
    def _reject_bad_pin():
        return unittest.TestCase().assertRaises(ValueError)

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

    def compare(self, memory, gp, a0, ra):
        before = dict(memory)
        projected = reference.compose(self.gc, self.wc, memory, gp, a0, ra)
        self.assertEqual(projected, reference.oracle(memory, gp, a0, ra))
        mem, trace, pc, site, saved_ra, end = projected
        expected = mem, byte_events(trace), pc, site, saved_ra, end
        for lang in ('c', 'cpp'):
            self.assertEqual(exercise(self.dlls[lang, 'base'], memory, gp, a0, ra), expected,
                             (lang, gp, a0, ra, memory))
        self.assertEqual(memory, before)
        return expected

    def test_gate_and_writer_paths(self):
        a0, gp = 0x1000, 0x3000
        for k in range(8):
            for state in (0, 3, 4, 255):
                for old in (0, 0x407):
                    for ra in (0x1234, 0x1235):
                        m = reference.fixture(a0, gp, k, state, (0xc0, 1, 1), old)
                        result = self.compare(m, gp, a0, ra)
                        reaches = (k == 0 and state != 4) or (k == 4 and state == 4)
                        self.assertEqual(result[5] is not None, reaches)
                        if reaches:
                            self.assertEqual(result[2], (ra & ~1) if old == 0x407 else 0x13c4e)
                        else:
                            self.assertFalse(any(e[1] in (writer.DEST, writer.DEST + 1) for e in result[1]))

    def test_alias_controls_and_wrap(self):
        for a0 in (0x1000, 0xfffffff9):
            for i in (6, 7, 8):
                for state in (3, 4):
                    gp = (a0 + i - 352) & reference.MASK
                    sources = (0xc0, 0x55, 1 if state == 3 else 0)
                    key = 0 if state == 3 else 4
                    alias = reference.fixture(a0, gp, key, state, sources, 0xffff)
                    control = reference.fixture(a0, 0x3000, key, state, sources, 0xffff)
                    for ra in (0x1234, 0x1235):
                        aa = self.compare(alias, gp, a0, ra)
                        cc = self.compare(control, 0x3000, a0, ra)
                        addr = (a0 + i) & reference.MASK
                        self.assertEqual(aa[1][3 + i - 6], ('read', addr, int(state == 4)))
                        self.assertEqual(cc[1][3 + i - 6], ('read', addr, sources[i-6]))
                        self.assertNotEqual((aa[0][writer.DEST], aa[0][writer.DEST+1]),
                                            (cc[0][writer.DEST], cc[0][writer.DEST+1]))
        self.compare(reference.fixture(0xffffffff, 0xffffff50, 0, 3, (0xc0, 1, 1), 0),
                     0xffffff50, 0xffffffff, 0xffffffff)

    def test_compiled_mutant_witnesses(self):
        a0 = 0x1000
        rejected = reference.fixture(a0, 0x3000, 1, 3, (0xc0, 1, 1), 0)
        gp = a0 + 7 - 352
        alias = reference.fixture(a0, gp, 0, 3, (0xc0, 0x55, 1), 0xffff)
        for lang in ('c', 'cpp'):
            expected = self.compare(rejected, 0x3000, a0, 0x1235)
            mutant = exercise(self.dlls[lang, 'unconditional'], rejected, 0x3000, a0, 0x1235)
            self.assertIsNone(expected[5])
            self.assertIsNotNone(mutant[5])
            self.assertNotEqual(mutant, expected)
            for ra in (0xb340, 0xb341):
                expected = self.compare(rejected, 0x3000, a0, ra)
                mutant = exercise(self.dlls[lang, 'pc_only'], rejected, 0x3000, a0, ra)
                self.assertEqual(expected[2:6], (0xb340, 0xb370, ra, None))
                self.assertIsNotNone(mutant[5])
                self.assertNotEqual(mutant, expected)
            expected = self.compare(alias, gp, a0, 0x1235)
            mutant = exercise(self.dlls[lang, 'split'], alias, gp, a0, 0x1235, split=True)
            self.assertEqual(expected[1][4], ('read', a0 + 7, 0))
            self.assertEqual(mutant[1][4], ('read', a0 + 7, 0x55))
            self.assertNotEqual(mutant, expected)


if __name__ == '__main__':
    unittest.main()
