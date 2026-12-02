import ctypes as C
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import model
import bridge
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
IMAGE = model.IMAGE.read_bytes()
VCVARS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
U = C.c_uint32

def compile_lib(src, out, cpp, directory):
    if os.name == 'nt':
        mode = '/std:c++17 /TP' if cpp else '/std:c11 /TC'
        cmd = f'call "{VCVARS}" >nul && cl /nologo /LD {mode} /O2 /Fo"{directory / "model.obj"}" /Fe"{out}" "{src}" /link /IMPLIB:"{directory / "model.lib"}"'
        env = os.environ.copy(); env['TEMP'] = env['TMP'] = str(directory)
        subprocess.run(cmd, shell=True, cwd=HERE, env=env, check=True, stdout=subprocess.DEVNULL, timeout=30)
    else:
        subprocess.run([os.environ.get('CXX' if cpp else 'CC', 'g++' if cpp else 'gcc'), '-std='+('c++17' if cpp else 'c11'), '-O2', '-shared', '-fPIC', '-x', 'c++' if cpp else 'c', str(src), '-o', str(out)], cwd=directory, check=True, timeout=30)

def oracle(r, mem, start, provider):
    link = start + 4
    target = {0x14bb2:0x13084, 0x14c78:0x12f7a}[start]
    r[1] = link
    events = [('call', target, link)]
    pc = provider(r, mem, target)
    events.append(('return', pc))
    if pc == link:
        r[13], r[12], r[11], r[10], r[1] = 0, 100, 0, 0x960e, 0x14c0e
        pc = 0x9124
        events.append(('call', pc, 0x14c0e))
    return pc, events

def fixture():
    return [0] + [((i * 0xf1234567) & 0xffffffff) for i in range(1,32)], {0:17, 0xffffffff:99, 123:44}

def provider_for(start, case):
    def callback(r, mem, target):
        for i in range(1,32): r[i] = (0xffffffff + i) & 0xffffffff
        mem.clear(); mem.update({0xffffffff: 255, 0:0, 0x80000000:target & 255})
        if case == 'error': raise RuntimeError('provider failure')
        if case == 'x0': r[0] = 1
        return {'exact': start+4, 'other': start+6, 'none': None, 'error':None, 'x0':start+4}[case]
    return callback

class Tests(unittest.TestCase):
    def test_fixed_image_and_bytes(self):
        model.validate(IMAGE)
        offsets = [pc + i for pc, raw in model.BYTES.items() for i in range(len(bytes.fromhex(raw)))]
        for pc in offsets + [0x8000]:
            mutated = bytearray(IMAGE); mutated[pc-0x8000] ^= 1
            r, mem = fixture(); before = (r[:], mem.copy())
            with self.assertRaises(ValueError): model.run(mutated, r, mem, 0x14bb2, lambda *a: self.fail('called'))
            self.assertEqual((r,mem), before)
            if pc in offsets:
                import hashlib
                with patch.object(model, 'SHA', hashlib.sha256(mutated).hexdigest()):
                    with self.assertRaisesRegex(ValueError, 'instruction mismatch'):
                        model.validate(mutated)
        self.assertEqual(model.step(IMAGE, [0]*32, 0x14bb6), 0x14bfa)
        self.assertEqual(model.step(IMAGE, [0]*32, 0x14c7c), 0x14bfa)
        r = [0]*32
        self.assertEqual(model.step(IMAGE, r, 0x14c02), 0x14c06)
        self.assertEqual(r[10], 0x9c02)  # AUIPC wraps past 32 bits
        self.assertEqual(model.step(IMAGE, r, 0x14c06), 0x14c0a)
        self.assertEqual(r[10], 0x960e)

    def compare(self, impl, start, case):
        r, mem = fixture(); expected_r, expected_mem = fixture()
        expected = oracle(expected_r, expected_mem, start, provider_for(start, case))
        actual = impl(IMAGE, r, mem, start, provider_for(start, case))
        self.assertEqual((actual,r,mem), (expected,expected_r,expected_mem))

    def check_callback_cases(self, impl):
        for start in (0x14bb2, 0x14c78):
            for offset in (0, 0x14bb6 - 0x8000 if start == 0x14bb2 else 0x14c7c - 0x8000):
                image = bytearray(IMAGE)
                r, mem = fixture(); expected_r, expected_mem = fixture()
                def mutate(regs, memory, target):
                    image[offset] ^= 1
                    return provider_for(start, 'exact')(regs, memory, target)
                expected = oracle(expected_r, expected_mem, start, provider_for(start, 'exact'))
                self.assertEqual((impl(image, r, mem, start, mutate), r, mem),
                                 (expected, expected_r, expected_mem))
                self.assertNotEqual(image, IMAGE)

            for case in ('error', 'x0', 'negative', 'large', 'bool', 'length', 'type'):
                r, mem = fixture(); expected_r, expected_mem = fixture()
                expected_r[1] = start + 4
                def callback(regs, memory, target):
                    provider_for(start, 'other')(regs, memory, target)
                    if case == 'error': raise RuntimeError('provider failure')
                    if case == 'x0': regs[0] = 1
                    if case == 'length': regs.pop()
                    if case == 'type': regs[2] = True
                    return {'negative': -1, 'large': 0x100000000, 'bool': True}.get(case, start + 4)
                provider_for(start, 'other')(expected_r, expected_mem, 0x13084 if start == 0x14bb2 else 0x12f7a)
                if case == 'x0': expected_r[0] = 1
                if case == 'length': expected_r.pop()
                if case == 'type': expected_r[2] = True
                message = ('provider failure' if case == 'error' else
                           'invalid provider PC' if case in ('negative', 'large', 'bool') else 'invalid provider registers')
                with self.assertRaisesRegex(RuntimeError if case == 'error' else ValueError, '^' + message + '$'):
                    impl(IMAGE, r, mem, start, callback)
                self.assertEqual((r, mem), (expected_r, expected_mem))

    def test_guard_order(self):
        class Forbidden:
            def __getattr__(self, name):
                raise AssertionError('C called before validation: ' + name)
        lib = Forbidden()
        import hashlib
        for pc, raw in model.BYTES.items():
            for i in range(len(bytes.fromhex(raw))):
                image = bytearray(IMAGE); image[pc + i - 0x8000] ^= 1
                r, mem = fixture(); before = (r[:], mem.copy())
                with patch.object(model, 'SHA', hashlib.sha256(image).hexdigest()):
                    with self.assertRaisesRegex(ValueError, 'instruction mismatch'):
                        bridge.run(lib, image, r, mem, 0x14bb2, lambda *a: self.fail('provider called'))
                self.assertEqual((r, mem), before)
        image = bytearray(IMAGE); image[0] ^= 1
        for impl in (model.run, lambda *args: bridge.run(lib, *args)):
            r, mem = fixture(); before = (r[:], mem.copy())
            def forbidden(*args): self.fail('provider called before validation')
            with self.assertRaisesRegex(ValueError, '^image hash mismatch$'):
                impl(image, r, mem, 0x14bb2, forbidden)
            self.assertEqual((r, mem), before)
            with self.assertRaisesRegex(ValueError, '^image hash mismatch$'):
                impl(image, r, mem, 0, forbidden)
            with self.assertRaisesRegex(ValueError, '^invalid input$'):
                impl(IMAGE, r, mem, 0, forbidden)
            self.assertEqual((r, mem), before)

    def test_decoder(self):
        self.check_callback_cases(model.run)
        for start in (0x14bb2, 0x14c78):
            for case in ('exact', 'other', 'none'):
                self.compare(model.run, start, case)
            for case in ('error', 'x0'):
                r, mem = fixture()
                with self.assertRaises(RuntimeError if case == 'error' else ValueError):
                    model.run(IMAGE, r, mem, start, provider_for(start, case))
                self.assertEqual(r[31], 30)
                self.assertIn(0xffffffff, mem)

    def test_compiled_and_mutants(self):
        source = (HERE/'projection.c').read_text()
        mutations = [('0x13084u','0x13086u'), ('start + 4u','start + 2u'), ('0x14c0eu','0x14c10u'), ('0x14c02u','0x14c00u')]
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            d = Path(tmp)
            for cpp in (False, True):
                for idx, mutation in enumerate([None] + mutations):
                    src = d / ('candidate%d.c' % idx)
                    text = source if mutation is None else source.replace(*mutation)
                    if mutation is not None: self.assertEqual(source.count(mutation[0]), 1)
                    src.write_text(text)
                    out = d / ('candidate%d_%d.%s' % (idx, cpp, 'dll' if os.name == 'nt' else 'so'))
                    compile_lib(src, out, cpp, d)
                    lib = C.CDLL(str(out))
                    try:
                        impl = lambda image,r,mem,start,provider: bridge.run(lib,image,r,mem,start,provider)
                        if mutation is None:
                            self.check_callback_cases(impl)
                            for start in (0x14bb2,0x14c78):
                                for case in ('exact','other','none'): self.compare(impl,start,case)
                                for case in ('error','x0'):
                                    r, mem = fixture()
                                    with self.assertRaises(RuntimeError if case == 'error' else ValueError): impl(IMAGE,r,mem,start,provider_for(start,case))
                                    self.assertEqual(r[31],30)
                        else:
                            for start in (0x14bb2, 0x14c78):
                                r, mem = fixture(); expected_r, expected_mem = fixture()
                                seen = []
                                def callback(regs, memory, target):
                                    seen.append((target, regs[1]))
                                    return provider_for(start, 'exact')(regs, memory, target)
                                expected = oracle(expected_r, expected_mem, start, provider_for(start, 'exact'))
                                if idx == 2:
                                    with self.assertRaisesRegex(ValueError, '^resume$'):
                                        impl(IMAGE, r, mem, start, callback)
                                    self.assertEqual(seen, [({0x14bb2: 0x13084, 0x14c78: 0x12f7a}[start], start + 2)])
                                    provider_for(start, 'exact')(expected_r, expected_mem, seen[0][0])
                                    self.assertEqual((r, mem), (expected_r, expected_mem))
                                else:
                                    actual = impl(IMAGE, r, mem, start, callback)
                                    if idx == 1 and start == 0x14bb2:
                                        expected[1][0] = ('call', 0x13086, start + 4)
                                        expected_mem[0x80000000] = 0x86
                                    if idx == 3:
                                        expected_r[1] = 0x14c10
                                        expected[1][-1] = ('call', 0x9124, 0x14c10)
                                    if idx == 4: expected_r[10] = 0x960c
                                    self.assertEqual((actual, r, mem), (expected, expected_r, expected_mem))
                    finally:
                        if os.name == 'nt':
                            k = C.WinDLL('kernel32', use_last_error=True); k.FreeLibrary.argtypes = [C.c_void_p]; k.FreeLibrary(lib._handle)
                        else:
                            import _ctypes
                            _ctypes.dlclose(lib._handle)

if __name__ == '__main__': unittest.main()
