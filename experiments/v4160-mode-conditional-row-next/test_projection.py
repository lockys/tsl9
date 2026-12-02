"""Compile C and C++ projections and compare ordered effects to the pinned decoder."""
import ctypes
import hashlib
import itertools
import subprocess
import tempfile
import unittest
from pathlib import Path
import test_local as ref

HERE = Path(__file__).resolve().parent
LLVM = Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin')
READ = ctypes.CFUNCTYPE(ctypes.c_ubyte, ctypes.c_void_p, ctypes.c_uint32)
WRITE = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_ubyte)

# Each replacement is applied only to a temporary C build, never projection.c.
MUTATIONS = {
    'column': ('(v + 1) & 15', '(v + 2) & 15'),
    'phase': ('if (phase) { mode = 0;', 'if (!phase) { mode = 0;'),
    'mode5': ('if (mode == 5)', 'if (mode == 4)'),
    'countdown': ('(count - 1) & 255', '(count + 1) & 255'),
    'alias_order': (
        'v = rd(ctx, record + 4);\n    if (phase != 255) {\n        wr(ctx, state + 2, (u8)((phase + 1) % 3));\n        if (phase) { mode = 0; goto selected; }\n    }',
        'if (phase != 255) {\n        wr(ctx, state + 2, (u8)((phase + 1) % 3));\n        v = rd(ctx, record + 4);\n        if (phase) { mode = 0; goto selected; }\n    } else { v = rd(ctx, record + 4); }'),
}

class TestProjection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = ref.BIN.read_bytes()
        if hashlib.sha256(cls.image).hexdigest() != ref.SHA:
            raise ValueError('BIN SHA mismatch')
        cls.temp = tempfile.TemporaryDirectory()
        cls.libraries = []
        cls.addClassCleanup(cls.cleanup_build)
        source = (HERE / 'projection.c').read_text()
        builds = [('c', 'c11', None), ('c++', 'c++17', None)]
        builds += [('c', 'c11', name) for name in MUTATIONS]
        cls.mutants = {}
        for lang, standard, mutation in builds:
            name = standard + ('-' + mutation if mutation else '')
            src = Path(cls.temp.name) / (name + '.c')
            if mutation:
                old, new = MUTATIONS[mutation]
                if source.count(old) != 1: raise ValueError('mutation site changed: ' + mutation)
                src.write_text(source.replace(old, new))
            else:
                src.write_text(source)
            obj, dll = src.with_suffix('.obj'), src.with_suffix('.dll')
            subprocess.run([str(LLVM / 'clang.exe'), '--target=x86_64-pc-windows-msvc', '-std='+standard,
                            '-Wall', '-Wextra', '-Werror', '-x', lang, '-c', str(src), '-o', str(obj)], check=True)
            subprocess.run([str(LLVM / 'ld.lld.exe'), '-flavor', 'link', '/dll', '/noentry', '/nodefaultlib',
                            '/out:'+str(dll), str(obj)], check=True)
            lib = ctypes.CDLL(str(dll)); fn = lib.consumer
            fn.argtypes = [ctypes.c_void_p, READ, WRITE, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32)]
            fn.restype = ctypes.c_int
            cls.libraries.append(lib)
            if mutation: cls.mutants[mutation] = lib

    @classmethod
    def cleanup_build(cls):
        import _ctypes
        for lib in cls.libraries:
            _ctypes.FreeLibrary(lib._handle)
        cls.libraries.clear()
        cls.temp.cleanup()

    def compare(self, fn, memory, record):
        cpu = ref.CPU(self.image, memory); cpu.r[10] = record
        stop = cpu.run(0xcedc, {0x12a08})
        mem, trace, errors = memory.copy(), [], []
        @READ
        def rd(_, addr):
            if addr not in mem:
                errors.append(addr); return 0
            v = mem[addr]; trace.append(('read', addr, v)); return v
        @WRITE
        def wr(_, addr, v):
            if addr not in mem: errors.append(addr)
            mem[addr] = v; trace.append(('write', addr, v))
        lookup = ctypes.c_uint32(0xdeadbeef)
        result = fn(None, rd, wr, record, ctypes.byref(lookup))
        self.assertEqual(errors, [])
        expected_lookup = next((a for op, a, _ in reversed(cpu.trace) if op == 'read' and ref.TABLE <= a < ref.TABLE+4096), None) if stop != 'ret' else None
        return ((result, lookup.value, mem, trace),
                (0 if stop == 'ret' else 1, 0xdeadbeef if expected_lookup is None else expected_lookup, cpu.mem, cpu.trace))

    def test_differential(self):
        total = 0
        # Record placements include overlaps with every state byte and table cells.
        records = [ref.R] + [ref.S + i for i in range(-5, 4)] + [ref.TABLE + i for i in (-5, -4, -3, 0, 11, 80)]
        for record, enable, mode, phase, count, v, t in itertools.product(
                records, (0, 1, 255), (0, 2, 4, 5, 255), (0, 1, 2, 254, 255), (0, 1, 255), (0, 0x7f, 0xff), (0, 3, 255)):
            mem = ref.initial(mode, phase, count, v, t, enable)
            for i in range(6): mem.setdefault(record+i, (i*41+17)&255)
            # For non-overlap cases also exercise varying record data.
            if record == ref.R: mem[record+4], mem[record+5] = v, t
            for lib in self.libraries[:2]:
                actual, expected = self.compare(lib.consumer, mem, record)
                self.assertEqual(actual, expected, (record, enable, mode, phase, count, v, t))
            total += 1
        print('C11 and C++17 differential cases each:', total)

    def test_semantic_mutation(self):
        # Each witness checks both the unmodified projection and its named mutant
        # against the same pinned decoder, including full memory and ordered trace.
        cases = [
            ('column', ref.R, ref.initial(5, 0, 1, 0, 0)),
            ('phase', ref.R, ref.initial(4, 1, 1, 0, 0)),
            ('mode5', ref.R, ref.initial(5, 0, 1, 0x70, 3)),
            ('mode5', ref.R, ref.initial(4, 0, 1, 0x70, 3)),
            ('countdown', ref.R, ref.initial(4, 0, 1, 0, 0)),
            ('countdown', ref.R, ref.initial(4, 255, 0, 0, 0)),
            # record+4 aliases phase: the reordered read observes the write.
            ('alias_order', ref.S - 2, ref.initial(4, 0, 1, 0, 0)),
        ]
        for name, record, mem in cases:
            with self.subTest(mutant=name, record=record, state=[mem[ref.S+i] for i in range(4)]):
                for i in range(6): mem.setdefault(record+i, (i*41+17)&255)
                actual, expected = self.compare(self.libraries[0].consumer, mem, record)
                self.assertEqual(actual, expected)
                mutant, mutant_expected = self.compare(self.mutants[name].consumer, mem, record)
                self.assertEqual(mutant_expected, expected)
                self.assertNotEqual(mutant, expected)

if __name__ == '__main__': unittest.main()
