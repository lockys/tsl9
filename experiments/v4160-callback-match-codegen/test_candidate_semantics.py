"""Offline host comparison with the bounded 90cc..910e projection, not firmware execution."""
import ctypes as ct
import os
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'v4160-c35a-offline'))
import test_match_projection as projection

U = ct.c_uint32
NOTIFY = ct.CFUNCTYPE(None, U)
FINISH = ct.CFUNCTYPE(None, U, U)

class Entry(ct.Structure):
    _fields_ = [('unused', U), ('key', U), ('payload', U)]


def effects(ram, change, target):
    if change:
        projection.tails.put(ram, 0x20a6, 9, 1)
        projection.tails.put(ram, 0x4005c, 0x3333 - target)


def fixture(payload, target):
    regs, ram, _ = projection.fixture(2, payload)
    put = projection.tails.put
    put(ram, 0x501c, 0x77)
    put(ram, 0x20a6, 3, 1)
    put(ram, 0x4005c, target)
    return regs, ram


def run_candidate(lib, initial, change):
    table = (Entry * 3)()
    table[2] = Entry(0, get(initial, 0x501c, 4), get(initial, 0x5020, 4))
    ram = dict(initial)
    target = get(ram, 0x4005c, 4)
    notify_target = get(ram, 0x40068, 4) & ~1
    env = {'calls': [], 'seen': None}
    @NOTIFY
    def notify(value):
        env['calls'].append((notify_target, value))
        env['seen'] = (table[2].key, table[2].payload)
        effects(ram, change, target)
    @FINISH
    def finish1(flag, mask):
        env['finish'] = (0x1111, flag, mask)
    @FINISH
    def finish2(flag, mask):
        env['finish'] = (0x2222, flag, mask)
    # Explicit mapping of synthetic target values to distinguishable host callbacks.
    finish = {0x1111: finish1, 0x2222: finish2}[target]
    lib.candidate(table, 2, get(ram, 0x20a6, 1), notify, finish)
    return env, (table[2].key, table[2].payload)


def get(ram, address, width):
    return sum(ram[address+i] << (8*i) for i in range(width))


def run_projection(lib, regs, initial, change):
    ram = dict(initial)
    target_initial = get(ram, 0x4005c, 4)
    events, calls, trace = [], [], []
    @projection.MEM
    def mem(ctx, pc, addr, width, write, value):
        events.append(('write' if write else 'read', pc, addr, width))
        addresses = [addr+i for i in range(width)]
        if any(a not in ram for a in addresses): return 1
        if write:
            for i,a in enumerate(addresses): ram[a] = (value[0] >> (8*i)) & 255
        else: value[0] = sum(ram[a] << (8*i) for i,a in enumerate(addresses))
        return 0
    @projection.PROVIDER
    def provider(ctx, target, r, nextpc):
        calls.append((target, r[10], get(ram, 0x501c, 4), get(ram, 0x5020, 4)))
        effects(ram, change, target_initial)
        nextpc[0] = 0x90e0
        return 1
    @projection.STEP
    def step(ctx, pc): trace.append(pc)
    s = projection.State((U*32)(*regs), 0, None, mem, provider, step)
    status = lib.match_projection(ct.byref(s))
    return (status, s.pc, tuple(s.r), ram, tuple(events), tuple(trace)), calls


def run_decoder(code, regs, initial, change):
    pc, regs, ram, events, trace = projection.call.execute(code, regs, initial)
    calls = []
    if trace[-1] == 0x90de:
        calls.append((pc, regs[10], get(ram, 0x501c, 4), get(ram, 0x5020, 4)))
        effects(ram, change, get(initial, 0x4005c, 4))
        pc = 0x90e0
    if pc != 0x90e0: raise ValueError('unexpected decoder boundary')
    pc, regs, ram, tail_events, tail_trace = projection.tail.execute(code, regs, ram)
    return (0, pc, regs, ram, events + tail_events, trace + tail_trace), calls


class CandidateSemantics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (projection.probe.ROOT / projection.probe.BIN).read_bytes()
        cls.code = {**projection.prefix.code_from_bin(raw), **projection.tail.code_from_bin(raw)}
        cls.tmp = tempfile.TemporaryDirectory(prefix='candidate-sem-')
        cls.libs = {}
        candidate = (HERE / 'candidate.c').read_text(encoding='ascii')
        reference = (HERE.parent / 'v4160-c35a-offline' / 'match_projection.c').read_text(encoding='ascii')
        mutations = {'good': None, 'no-notify': ('if (payload) notify(payload);', 'if (payload) (void)payload;'),
                     'no-clear': ('table[index].key = 0;', '(void)table;')}
        for variant, mutation in mutations.items():
            text = candidate
            if mutation:
                if text.count(mutation[0]) != 1: raise ValueError('mutation marker')
                text = text.replace(*mutation)
            if os.name == 'nt': text = text.replace('void candidate(', '__declspec(dllexport) void candidate(')
            for lang in ('c', 'c++'):
                for opt in ('0', '2'):
                    name = variant + '-' + lang.replace('+', 'p') + opt
                    lib = projection.compile_lib(Path(cls.tmp.name), reference + '\n' + text, name, lang, opt)
                    lib.candidate.argtypes = [ct.POINTER(Entry), U, ct.c_ubyte, NOTIFY, FINISH]
                    lib.candidate.restype = None
                    cls.libs[variant, lang, opt] = lib

    @classmethod
    def tearDownClass(cls):
        if os.name == 'nt':
            import _ctypes
            for lib in cls.libs.values(): _ctypes.FreeLibrary(lib._handle)
        cls.libs.clear()
        cls.tmp.cleanup()

    def compare(self, lib, payload, target, change):
        regs, initial = fixture(payload, target)
        expected, decoder_calls = run_decoder(self.code, regs, initial, change)
        actual, calls = run_projection(lib, regs, initial, change)
        # Complete boundary state, RAM, attempted memory events and PC trace.
        self.assertEqual(actual, expected)
        self.assertEqual(calls, decoder_calls)
        status, pc, final_regs, ram, events, trace = actual
        self.assertEqual((status, pc), (0, 0x910e))
        accesses = [('read', 0x90d4, 0x5020, 4)]
        if payload: accesses.append(('read', 0x90dc, 0x40068, 4))
        accesses += [('read', 0x90ec, 0x1008, 4), ('read', 0x90ee, 0x100c, 4),
                     ('read', 0x90f2, 0x20a6, 1), ('write', 0x90fe, 0x501c, 4),
                     ('write', 0x9102, 0x5020, 4), ('read', 0x9106, 0x4005c, 4),
                     ('read', 0x910a, 0x1004, 4)]
        self.assertEqual(events, tuple(accesses))
        self.assertEqual((get(ram, 0x501c, 4), get(ram, 0x5020, 4)), (0, 0))
        notify_target = get(initial, 0x40068, 4) & ~1
        self.assertEqual(calls, [(notify_target, payload, 0x77, payload)] if payload else [])
        live_target = 0x3333-target if payload and change else target
        live_flag = 9 if payload and change else 3
        self.assertEqual((final_regs[6], final_regs[10], final_regs[11]), (live_target, live_flag, 4))
        env, cleared = run_candidate(lib, initial, change)
        self.assertEqual(cleared, (0, 0))
        self.assertEqual(env['calls'], [(notify_target, payload)] if payload else [])
        self.assertEqual(env['seen'], (0x77, payload) if payload else None)
        self.assertEqual(env.get('finish'), (target, 3, 4))

    def test_comparison_and_controls(self):
        for lang in ('c', 'c++'):
            for opt in ('0', '2'):
                for payload in (0, 0x12345679):
                    for target in (0x1111, 0x2222):
                        for change in (False, True):
                            with self.subTest(lang=lang, opt=opt, payload=payload, target=target, change=change):
                                self.compare(self.libs['good', lang, opt], payload, target, change)
                for mutant in ('no-notify', 'no-clear'):
                    with self.subTest(lang=lang, opt=opt, mutant=mutant):
                        with self.assertRaises(AssertionError):
                            self.compare(self.libs[mutant, lang, opt], 0x12345679, 0x1111, True)

if __name__ == '__main__':
    unittest.main()
