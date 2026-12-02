import ctypes as C
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import bridge

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'v4160-dispatch-14bac-next' / 'model.c'
VCVARS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
MASK = 0xffffffff
IMAGE = bridge.call.IMAGE.read_bytes()

# Independent straight-line oracle: does not invoke either model or compiled C.
def reference(regs, mem, scenario, provider):
    r, m, ev = regs, mem, []
    pc = 0x17b92
    def read(a, n):
        value = 0
        for i in range(n):
            p = (a+i) & MASK
            if p not in m:
                ev.append(('missing', p))
                raise KeyError(hex(p))
            value |= m[p] << (8*i)
        ev.append(('read', a & MASK, n, value))
        return value
    def write(a, v, n):
        for i in range(n):
            p = (a+i) & MASK
            m[p] = (v >> (8*i)) & 255
            ev.append(('write', p, m[p]))
    try:
        r[1] = 0x14bac
        ev.append(('enter', 0x17b92))
        pc = 0x17b96
        r[15] = read((r[3]+378)&MASK, 1)
        if r[15] == 0:
            r[2] = (r[2]-16)&MASK
            r[13], r[12], r[11], r[10] = 0, 100, 0, 0x176a0
            write((r[2]+12)&MASK, r[1], 4)
            write((r[3]+377)&MASK, 0, 1)
            r[1] = 0x17bb4
            ev.append(('call', 0x9124, 0x17bb4))
            dest = provider(scenario, r, m, ev)
            r[0] = 0
            if dest != 0x17bb4:
                return ('stop', dest), dest, ev
            pc = 0x17bb6
            r[1] = read((r[2]+12)&MASK, 4)
            pc = 0x17bba
            r[10] = read((r[3]+378)&MASK, 1)
            r[2] = (r[2]+16)&MASK
        else:
            if scenario == 'changing':
                m[(r[3]+378)&MASK] = 0xa5
            pc = 0x17bc2
            r[10] = read((r[3]+378)&MASK, 1)
        pc = r[1] & ~1
        ev.append(('return', pc))
        if pc != 0x14bac:
            return ('stop', pc), pc, ev
        pc = 0x14bac
        value = read((r[8]+1)&MASK, 1)
        r[15] = value
        pc = 0x14c78 if value == 0 else 0x14bb2
        return ('return', pc), pc, ev
    except KeyError as e:
        return ('missing', e.args[0]), pc, ev

def callback(name, r, mem, events):
    if name == 'gp-sp':
        r[3], r[2] = 0x3000, 0x4000
        mem.update({0x400c: 0xac, 0x400d: 0x4b, 0x400e: 1, 0x400f: 0, 0x317a: 9})
    if name == 'return-alias':
        r[8] = 0x6000
        mem[0x6001] = 0
    if name == 'post-store-alias':
        r[8] = 0x1178  # post-read observes the byte stored at GP+377
    if name == 'second-missing':
        del mem[0x117a]
    if name == 'none': return None
    if name == 'alternate': return 0x1234
    return 0x17bb4

class Changing(bridge.tail.Machine):
    def read(self, address, size):
        if size == 1 and not any(e[0] == 'return' for e in self.events) and any(e[0] == 'read' for e in self.events):
            self.mem[address] = 0xa5
        return super().read(address, size)

def fixture(name):
    r = [((i * 0x1020304) & MASK) for i in range(32)]
    r[0], r[1], r[2], r[3], r[8] = 0, 0x11111111, 0x2000, 0x1000, 0x5000
    mem = {0x117a: 0 if name in ('slow', 'gp-sp', 'alias', 'none', 'alternate', 'second-missing', 'word-missing', 'return-alias', 'post-store-alias') else 4, 0x5001: 0 if name == 'zero' else 0x80}
    mem[0x5000] = 0x37
    if name == 'alias': r[2] = 0x117d
    if name == 'wrap': r[3], r[8], mem = 0xfffffe87, 0xffffffff, {1: 7, 0: 0}
    if name == 'missing-first': del mem[0x117a]
    if name == 'missing-post': del mem[0x5001]
    return r, mem

def compile_one(src, out, lang, opt, directory):
    if os.name == 'nt':
        std, mode = ('/std:c11', '/TC') if lang == 'c11' else ('/std:c++17', '/TP')
        cmd = (f'call "{VCVARS}" >nul && cl /nologo /LD {std} {mode} {opt} '
               f'/I"{SOURCE.parent}" /Fo"{directory / "model.obj"}" /Fe"{out}" "{src}" '
               f'/link /EXPORT:dispatch /IMPLIB:"{directory / "model.lib"}"')
        env = os.environ.copy(); env['TEMP'] = env['TMP'] = str(directory)
        subprocess.run(cmd, shell=True, cwd=HERE, env=env, check=True, stdout=subprocess.DEVNULL)
    else:
        compiler = os.environ.get('CC', 'gcc') if lang == 'c11' else os.environ.get('CXX', 'g++')
        subprocess.run([compiler, '-std='+lang, opt, '-shared', '-fPIC', '-I'+str(SOURCE.parent), '-x', 'c' if lang == 'c11' else 'c++', str(src), '-o', str(out)], cwd=directory, check=True)

def unload(lib):
    if os.name == 'nt':
        k = C.WinDLL('kernel32', use_last_error=True)
        k.FreeLibrary.argtypes = [C.c_void_p]; k.FreeLibrary.restype = C.c_int
        if not k.FreeLibrary(lib._handle): raise C.WinError(C.get_last_error())
    else:
        import _ctypes
        _ctypes.dlclose(lib._handle)

class Tests(unittest.TestCase):
    def test_cleanup_on_failure(self):
        path = None
        with self.assertRaisesRegex(RuntimeError, 'sentinel'):
            with tempfile.TemporaryDirectory(dir=HERE) as tmp:
                path = Path(tmp)
                (path / 'partial').write_text('partial')
                raise RuntimeError('sentinel')
        self.assertFalse(path.exists())

    def test_compile_and_load_failure_cleanup(self):
        from unittest.mock import patch
        path = None
        with self.assertRaises(subprocess.CalledProcessError):
            with tempfile.TemporaryDirectory(dir=HERE) as tmp:
                path = Path(tmp)
                with patch('subprocess.run', side_effect=subprocess.CalledProcessError(1, 'compiler')):
                    compile_one(SOURCE, path / 'bad.dll', 'c11', '/Od' if os.name == 'nt' else '-O0', path)
        self.assertFalse(path.exists())
        with self.assertRaises(OSError):
            with tempfile.TemporaryDirectory(dir=HERE) as tmp:
                path = Path(tmp)
                invalid = path / 'invalid.dll'
                invalid.write_bytes(b'not a library')
                C.CDLL(str(invalid))
        self.assertFalse(path.exists())

    def test_loaded_library_failure_cleanup(self):
        path = None
        with self.assertRaisesRegex(RuntimeError, 'loaded sentinel'):
            with tempfile.TemporaryDirectory(dir=HERE) as tmp:
                path = Path(tmp)
                out = path / ('test.dll' if os.name == 'nt' else 'test.so')
                compile_one(SOURCE, out, 'c11', '/Od' if os.name == 'nt' else '-O0', path)
                lib = C.CDLL(str(out))
                try:
                    raise RuntimeError('loaded sentinel')
                finally:
                    unload(lib)
        self.assertFalse(path.exists())

    def check_exceptions(self, lib):
        for error in (ValueError('provider'), bridge.tail.MissingRead('provider missing')):
            regs, memory = fixture('slow')
            events = []
            def fail(m):
                self.assertIs(m.r, regs)
                self.assertIs(m.mem, memory)
                events.extend(m.events)
                m.r[0] = 42
                m.r[8] = 0x6000
                m.mem[0x6001] = 3
                raise error
            with self.assertRaises(type(error)) as caught:
                bridge.run(IMAGE, regs, memory, fail, lib)
            self.assertIs(caught.exception, error)
            self.assertEqual((regs[0], regs[8], memory[0x6001]), (42, 0x6000, 3))
            self.assertEqual(events[-1], ('call', 0x9124, 0x17bb4))
            self.assertIn(('write', 0x1179, 0), events)

        class BrokenRead(bridge.tail.Machine):
            def read(self, address, size):
                if address == 0x5001:
                    self.events.append(('broken', address))
                    raise ValueError('post read')
                return super().read(address, size)
        regs, memory = fixture('fast')
        machines = []
        class Tracked(BrokenRead):
            def __init__(self, r, m):
                super().__init__(r, m)
                machines.append(self)
        with self.assertRaisesRegex(ValueError, 'post read'):
            bridge.run(IMAGE, regs, memory, lambda m: None, lib, Tracked)
        self.assertEqual(regs[10], 4)
        self.assertEqual(regs[1], 0x14bac)
        self.assertEqual(machines[0].events[-1], ('broken', 0x5001))

        class InterruptedRead(bridge.tail.Machine):
            def read(self, address, size):
                if address == 0x5001:
                    raise KeyboardInterrupt('post read interrupted')
                return super().read(address, size)
        regs, memory = fixture('fast')
        with self.assertRaisesRegex(KeyboardInterrupt, 'post read interrupted'):
            bridge.run(IMAGE, regs, memory, lambda m: None, lib, InterruptedRead)
        self.assertEqual(regs[1], 0x14bac)
        self.assertEqual(regs[10], 4)

    def test_matrix(self):
        self.assertEqual(hashlib.sha256(IMAGE).hexdigest(), '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667')
        text = SOURCE.read_text()
        variants = [text, text.replace('regs[8] + 1u', 'regs[8]'), text.replace('byte == 0', 'byte != 0')]
        self.assertTrue(all(v != text for v in variants[1:]))
        names = ('fast', 'zero', 'slow', 'gp-sp', 'alias', 'changing', 'wrap', 'none', 'alternate', 'missing-first', 'missing-post', 'second-missing', 'word-missing', 'return-alias', 'post-store-alias')
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            d = Path(tmp)
            for lang in ('c11', 'c++17'):
                for opt in (('/Od', '/O2') if os.name == 'nt' else ('-O0', '-O2')):
                    for variant, source in enumerate(variants):
                        src = SOURCE if variant == 0 else d / ('mutant%d.c' % variant)
                        if variant: src.write_text(source)
                        out = d / ('v%d%s' % (variant, '.dll' if os.name == 'nt' else '.so'))
                        compile_one(src, out, lang, opt, d)
                        lib = C.CDLL(str(out))
                        try:
                            if variant == 0:
                                self.check_exceptions(lib)
                            if variant:
                                for name in ('fast', 'zero'):
                                    regs, memory = fixture(name)
                                    result = bridge.run(IMAGE, regs, memory, lambda m: 0x17bb4, lib)
                                    if variant == 1:
                                        self.assertEqual(result[2][-1], ('read', 0x5000, 1, 0x37))
                                        self.assertEqual(regs[15], 0x37)
                                        self.assertEqual(result[1], 0x14bb2)
                                    else:
                                        value = 0 if name == 'zero' else 0x80
                                        self.assertEqual(result[2][-1], ('read', 0x5001, 1, value))
                                        self.assertEqual(regs[15], value)
                                        self.assertEqual(result[1], 0x14bb2 if value == 0 else 0x14c78)
                                continue
                            for name in names:
                                regs, memory = fixture(name)
                                expected_r, expected_m = regs[:], dict(memory)
                                if name == 'word-missing':
                                    def cb(m):
                                        m.r[2] = 0x4000
                                        m.mem[0x400c] = 0x12
                                        return 0x17bb4
                                    def ref_cb(n, r, m, e):
                                        r[2] = 0x4000; m[0x400c] = 0x12
                                        return 0x17bb4
                                else:
                                    def cb(m, n=name): return callback(n, m.r, m.mem, m.events)
                                    ref_cb = callback
                                expected = reference(expected_r, expected_m, name, ref_cb)
                                actual = bridge.run(IMAGE, regs, memory, cb, lib, Changing if name == 'changing' else bridge.tail.Machine)
                                observed = (actual, regs, memory)
                                wanted = (expected, expected_r, expected_m)
                                with self.subTest(lang=lang, opt=opt, name=name):
                                    self.assertEqual(observed, wanted)
                                    if name == 'alias': self.assertEqual(actual[1], 0x14b00)
                                    if name == 'post-store-alias':
                                        self.assertEqual(actual[2][-1], ('read', 0x1179, 1, 0))
                                        self.assertEqual(actual[1], 0x14c78)
                        finally: unload(lib)

if __name__ == '__main__': unittest.main()
