"""Bounded offline comparison; the RV32 model stops before the finish call."""
import ctypes as ct
import os
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_candidate_semantics as old

p = old.projection
U, NOTIFY, FINISH, Entry = old.U, old.NOTIFY, old.FINISH, old.Entry


def model(lib, code, payload, target, change, alias):
    regs, initial = old.fixture(payload, target)
    flagaddr = 0x501c if alias else 0x20a6
    if alias:
        regs[3] = flagaddr - 166
    def effects(ram):
        if change:
            p.tails.put(ram, flagaddr, 9, 1)
            p.tails.put(ram, 0x4005c, 0x3333-target)
    def execute(compiled):
        ram = dict(initial)
        calls, events, trace = [], [], []
        if compiled:
            @p.MEM
            def mem(ctx, pc, addr, width, write, value):
                events.append(('write' if write else 'read', pc, addr, width))
                if any(addr+i not in ram for i in range(width)): return 1
                if write: p.tails.put(ram, addr, value[0], width)
                else: value[0] = old.get(ram, addr, width)
                return 0
            @p.PROVIDER
            def provider(ctx, dest, r, nextpc):
                calls.append((dest, r[10], old.get(ram, 0x501c, 4), old.get(ram, 0x5020, 4)))
                effects(ram); nextpc[0] = 0x90e0
                return 1
            @p.STEP
            def step(ctx, pc): trace.append(pc)
            s = p.State((U*32)(*regs), 0, None, mem, provider, step)
            status = lib.match_projection(ct.byref(s))
            return (status, s.pc, tuple(s.r), ram, tuple(events), tuple(trace)), calls
        pc, r, ram, ev, tr = p.call.execute(code, regs, ram)
        if tr[-1] == 0x90de:
            calls.append((pc, r[10], old.get(ram, 0x501c, 4), old.get(ram, 0x5020, 4)))
            effects(ram); pc = 0x90e0
        if pc != 0x90e0: raise ValueError('unexpected boundary')
        pc, r, ram, ev2, tr2 = p.tail.execute(code, r, ram)
        return (0, pc, r, ram, ev+ev2, tr+tr2), calls
    return initial, flagaddr, execute(True), execute(False)


def host(lib, initial, payload, target, change, alias):
    table = (Entry*3)()
    table[2] = Entry(0, old.get(initial, 0x501c, 4), payload)
    flag = ct.c_ubyte(3)
    lsb_offset = 0 if sys.byteorder == 'little' else ct.sizeof(U) - 1
    flagptr = (ct.cast(ct.byref(table[2], Entry.key.offset + lsb_offset), ct.POINTER(ct.c_ubyte))
               if alias else ct.pointer(flag))
    result = {'calls': [], 'finish': None}
    @FINISH
    def finish1(f, m): result['finish'] = (0x1111, f, m)
    @FINISH
    def finish2(f, m): result['finish'] = (0x2222, f, m)
    funcs = {0x1111: finish1, 0x2222: finish2}
    selected = FINISH(funcs[target])
    @NOTIFY
    def notify(value):
        result['calls'].append((old.get(initial, 0x40068, 4) & ~1, value,
                                table[2].key, table[2].payload))
        if change:
            flagptr[0] = 9
            ct.memmove(ct.byref(selected), ct.byref(funcs[0x3333-target]), ct.sizeof(selected))
    lib.candidate(table, 2, flagptr, notify, ct.byref(selected))
    return result, (table[2].key, table[2].payload)


class LateCandidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (p.probe.ROOT / p.probe.BIN).read_bytes()
        cls.code = {**p.prefix.code_from_bin(raw), **p.tail.code_from_bin(raw)}
        cls.tmp = tempfile.TemporaryDirectory(prefix='late-candidate-')
        cls.libs = {}
        source = (HERE/'late_candidate.c').read_text(encoding='ascii')
        ref = (HERE.parent/'v4160-c35a-offline'/'match_projection.c').read_text(encoding='ascii')
        for variant in ('good', 'early_flag', 'early_finish'):
            text = source
            if variant == 'early_flag':
                line = '    unsigned char live_flag = *flag;\n'
                if text.count(line) != 1: raise ValueError('mutation marker')
                text = text.replace(line, '').replace('    u32 payload =', line+'    u32 payload =')
            if variant == 'early_finish':
                marker = '    u32 payload ='
                call = '    (*finish)(live_flag, (1u << (index & 31u)) & 65535u);'
                if text.count(marker) != 1 or text.count(call) != 1: raise ValueError('mutation marker')
                text = text.replace(marker, '    finish_fn early_finish = *finish;\n'+marker)
                text = text.replace(call, '    early_finish(live_flag, (1u << (index & 31u)) & 65535u);')
            if os.name == 'nt': text = text.replace('void candidate(', '__declspec(dllexport) void candidate(')
            for lang in ('c', 'c++'):
                for opt in ('0', '2'):
                    lib = p.compile_lib(Path(cls.tmp.name), ref+'\n'+text, variant+lang.replace('+','p')+opt, lang, opt)
                    lib.candidate.argtypes = [ct.POINTER(Entry), U, ct.POINTER(ct.c_ubyte), NOTIFY, ct.POINTER(FINISH)]
                    cls.libs[variant, lang, opt] = lib

    @classmethod
    def tearDownClass(cls):
        if os.name == 'nt':
            import _ctypes
            for lib in cls.libs.values(): _ctypes.FreeLibrary(lib._handle)
        cls.libs.clear(); cls.tmp.cleanup()

    def compare(self, lib, payload, target, change, alias, variant='good'):
        initial, flagaddr, actual, decoded = model(lib, self.code, payload, target, change, alias)
        self.assertEqual(actual, decoded)
        (status, pc, regs, ram, events, trace), calls = actual
        self.assertEqual((status, pc), (0, 0x910e))
        self.assertEqual([(e[0], e[2]) for e in events if e[0] == 'write'], [('write', 0x501c), ('write', 0x5020)])
        self.assertLess(next(i for i,e in enumerate(events) if e[1] == 0x90f2), next(i for i,e in enumerate(events) if e[1] == 0x90fe))
        self.assertEqual(next(e[2] for e in events if e[1] == 0x90f2), flagaddr)
        result, cleared = host(lib, initial, payload, target, change, alias)
        self.assertEqual(result['calls'], calls)
        self.assertEqual(cleared, (old.get(ram, 0x501c, 4), old.get(ram, 0x5020, 4)))
        expected = (regs[6], regs[10], regs[11])
        if variant == 'good':
            self.assertEqual(result['finish'], expected)
        elif variant == 'early_flag':
            self.assertEqual(expected, (0x2222, 9, 4))
            self.assertEqual(result['finish'], (0x2222, 3, 4))
            self.assertNotEqual(result['finish'][1], expected[1])
        elif variant == 'early_finish':
            self.assertEqual(expected, (0x2222, 9, 4))
            self.assertEqual(result['finish'], (0x1111, 9, 4))
            self.assertNotEqual(result['finish'][0], expected[0])
        else:
            self.fail('unknown variant')

    def test_rv32_profile(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location('late_codegen_probe', HERE/'probe.py')
        probe = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(probe)
        if not probe.CLANG.is_file():
            self.skipTest('original probe clang unavailable')
        ref = probe.original(probe.BIN.read_bytes())
        previous = probe.HERE
        try:
            with tempfile.TemporaryDirectory(prefix='late-rv32-') as tmp:
                directory = Path(tmp)
                (directory/'candidate.c').write_bytes((HERE/'late_candidate.c').read_bytes())
                probe.HERE = directory
                expected_bytes = ('011106ce22cc26ca4ac84ec652c42e84b145b304b402aa9488443a89328a93898400'
                                  '11c1829603450a0023a20400832709008545b3958500c205c18123a00900f2406244'
                                  'd2444249b249224a05618287')
                outputs = {}
                for lang in ('c', 'cpp'):
                    obj = directory/(lang+'.o')
                    probe.compile_one(lang, obj)
                    info = probe.inspect(obj, ref)
                    print('\nRV32', lang, 'length', info['length'], 'bytes', info['machine_bytes'],
                          'raw_equal', info['raw_byte_equal'], 'relocation_free_equal', info['relocation_free_byte_identical'])
                    self.assertEqual(info['length'], 80, lang)
                    self.assertEqual(info['machine_bytes'], expected_bytes, lang)
                    self.assertFalse(info['raw_byte_equal'])
                    self.assertFalse(info['relocation_free_byte_identical'])
                    outputs[lang] = info['machine_bytes']
                self.assertEqual(outputs['c'], outputs['cpp'])
        finally:
            probe.HERE = previous

    def test_all(self):
        for lang in ('c', 'c++'):
            for opt in ('0', '2'):
                for payload in (0, 0x12345679):
                    for target in (0x1111, 0x2222):
                        for change in (False, True):
                            for alias in (False, True):
                                with self.subTest(lang=lang, opt=opt, payload=payload, target=target, change=change, alias=alias):
                                    self.compare(self.libs['good',lang,opt], payload, target, change, alias)
                for variant in ('early_flag', 'early_finish'):
                    with self.subTest(lang=lang, opt=opt, variant=variant):
                        self.compare(self.libs[variant,lang,opt], 0x12345679, 0x1111, True, False, variant)

if __name__ == '__main__': unittest.main()
