"""Ordered callback observations against the bounded, BIN-identified model."""
import ctypes as ct
from pathlib import Path
import os
import tempfile
import unittest

import probe
import scan_match_prefix as prefix
import scan_match_zero_tail as tail
import test_match_projection as base


def snapshot(r, ram):
    return tuple(r), tuple(sorted(ram.items()))


def reference(code, regs, memory, live, mode, dr=(), dw=()):
    result = base.python_expected(code, regs, memory, live, mode, dr, dw)
    status, pc, final_regs, final_ram, accesses, steps = result
    ram = dict(memory)
    events = iter(accesses)
    pending = next(events, None)
    rows = []
    for step in steps:
        rows.append(('step', step))
        if pending is not None and pending[1] == step:
            kind, _, addr, width = pending
            aa = [(addr + i) & 0xffffffff for i in range(width)]
            ok = all(a in ram and a not in (dw if kind == 'write' else dr) for a in aa)
            value = 0 if kind == 'write' else None
            rows.append(('attempt', step, kind, addr, width, value))
            if ok:
                if kind == 'write':
                    for a in aa: ram[a] = 0
                else:
                    value = sum(ram[a] << (8*i) for i, a in enumerate(aa))
                rows.append(('success', step, kind, value))
            else:
                rows.append(('fault', step, kind))
            pending = next(events, None)
        if step == 0x90de:
            boundary = base.call.execute(code, regs, memory, dr)
            rows.append(('provider-in', boundary[0], snapshot(boundary[1], ram)))
            ram[0x30a6] = 0x91
            nextpc = 0x90e0 if mode == 'return' else 0xdeadbeee
            rows.append(('provider-out', nextpc, mode != 'stop', snapshot(live, ram)))
    if pending is not None:
        raise AssertionError('unmatched model access')
    rows.append(('end', status, pc, snapshot(final_regs, final_ram)))
    return rows


def observed(lib, regs, memory, live, mode, dr=(), dw=()):
    ram = dict(memory); rows = []
    @base.MEM
    def access(ctx, pc, addr, width, write, value):
        kind = 'write' if write else 'read'
        rows.append(('attempt', pc, kind, addr, width, value[0] if write else None))
        aa = [(addr+i) & 0xffffffff for i in range(width)]
        if any(a not in ram or a in (dw if write else dr) for a in aa):
            rows.append(('fault', pc, kind)); return 1
        if write:
            for i, a in enumerate(aa): ram[a] = (value[0] >> (8*i)) & 255
        else:
            value[0] = sum(ram[a] << (8*i) for i, a in enumerate(aa))
        rows.append(('success', pc, kind, value[0])); return 0
    @base.PROVIDER
    def provider(ctx, target, r, nextpc):
        rows.append(('provider-in', target, snapshot(r[:32], ram)))
        for i, v in enumerate(live): r[i] = v
        ram[0x30a6] = 0x91
        nextpc[0] = 0x90e0 if mode == 'return' else 0xdeadbeee
        rows.append(('provider-out', nextpc[0], mode != 'stop', snapshot(r[:32], ram)))
        return int(mode != 'stop')
    @base.STEP
    def step(ctx, pc): rows.append(('step', pc))
    state = base.State((base.U*32)(*regs), 0, None, access, provider, step)
    status = lib.match_projection(ct.byref(state))
    rows.append(('end', status, state.pc, snapshot(state.r, ram)))
    return rows


class AccessValues(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (probe.ROOT / probe.BIN).read_bytes()
        cls.code = {**prefix.code_from_bin(raw), **tail.code_from_bin(raw)}
        cls.tmp = tempfile.TemporaryDirectory(prefix='match-values-')
        source = (base.HERE / 'match_projection.c').read_text(encoding='ascii')
        changes = {
            'good': None,
            'bad-value': ('uint32_t v=0; STEP(p); if (s->mem(s->context,(p),(a),4,1,&v))',
                          'uint32_t v=1; STEP(p); if (s->mem(s->context,(p),(a),4,1,&v))'),
            'transient-value': ('ZERO(0x90fe,r[9]+4);',
                '{ uint32_t v=1; STEP(0x90fe); if (s->mem(s->context,0x90fe,r[9]+4,4,1,&v)) return 1; }\n    ZERO(0x90fe,r[9]+4);'),
            'late-provider': ('STEP(0x90de); next=r[15]&~(uint32_t)1; r[1]=0x90e0;',
                              'next=r[15]&~(uint32_t)1; r[1]=0x90e0;'),
        }
        # Move the call-site step after provider: same final state, wrong cross-provider order.
        cls.libs = {}
        for name, change in changes.items():
            text = source
            if change:
                if text.count(change[0]) != 1: raise ValueError(name)
                text = text.replace(*change)
            if name == 'late-provider':
                marker = 'returned=s->provider(s->context,next,r,&next);'
                if text.count(marker) != 1: raise ValueError(name)
                text = text.replace(marker, marker + '\n        STEP(0x90de);')
            for lang in ('c', 'c++'):
                for opt in ('0', '2'):
                    key = (name, lang, opt)
                    cls.libs[key] = base.compile_lib(Path(cls.tmp.name), text, name+'-'+lang.replace('+','p')+opt, lang, opt)

    @classmethod
    def tearDownClass(cls):
        if os.name == 'nt':
            import _ctypes
            for lib in cls.libs.values(): _ctypes.FreeLibrary(lib._handle)
        cls.libs.clear(); cls.tmp.cleanup()

    def test_observations(self):
        for payload in (0, 0x12345679):
            for alias in (False, True):
                regs, ram, live = base.fixture(2, payload, alias)
                for mode in (('return', 'stop', 'wrong') if payload else ('return',)):
                    baseline = reference(self.code, regs, ram, live, mode)
                    faults = [((), ())]
                    for row in baseline:
                        if row[0] == 'attempt':
                            _, _, kind, addr, width, _ = row
                            for i in range(width):
                                faults.append(((addr+i,), ()) if kind == 'read' else ((), (addr+i,)))
                    for dr, dw in faults:
                        expected = reference(self.code, regs, ram, live, mode, dr, dw)
                        for lang in ('c', 'c++'):
                            for opt in ('0', '2'):
                                with self.subTest(payload=payload, alias=alias, mode=mode, dr=dr, dw=dw, lang=lang, opt=opt):
                                    self.assertEqual(observed(self.libs['good', lang, opt], regs, ram, live, mode, dr, dw), expected)

    def test_compiled_mutants(self):
        regs, ram, live = base.fixture(2, 0x12345679)
        expected = reference(self.code, regs, ram, live, 'return')
        for name in ('bad-value', 'transient-value', 'late-provider'):
            for lang in ('c', 'c++'):
                for opt in ('0', '2'):
                    with self.subTest(name=name, lang=lang, opt=opt):
                        actual = observed(self.libs[name, lang, opt], regs, ram, live, 'return')
                        self.assertNotEqual(actual, expected)
                        if name in ('bad-value', 'transient-value'):
                            first = next(i for i, (a, b) in enumerate(zip(actual, expected)) if a != b)
                            self.assertEqual(expected[first], ('attempt', 0x90fe, 'write', 0x7004, 4, 0))
                            self.assertEqual(actual[first], ('attempt', 0x90fe, 'write', 0x7004, 4, 1))
                            self.assertEqual(expected[first+1], ('success', 0x90fe, 'write', 0))
                            self.assertEqual(actual[first+1], ('success', 0x90fe, 'write', 1))
                        if name == 'transient-value':
                            self.assertEqual(actual[-1], expected[-1])

    def test_handwritten_full_trace(self):
        # Deliberately independent of the decoder, fixture and Python reference.
        regs = [0]*32
        regs[2], regs[3], regs[8], regs[9] = 0x1000, 0x2000, 1, 0x3000
        live = regs.copy()
        ram = {}
        for addr, val in ((0x3010, 0xaaaaaaaa), (0x3014, 7),
                          (0x40068, 0x1235), (0x1008, 0x11111111),
                          (0x100c, 0x22222222), (0x1004, 0x33333333),
                          (0x4005c, 0x44444444)):
            for i in range(4): ram[addr+i] = (val >> (8*i)) & 255
        ram[0x20a6] = 0x42
        before = regs.copy(); before[1] = 0x90e0; before[10] = 7; before[15] = 0x1235
        after_ram = dict(ram); after_ram[0x30a6] = 0x91
        final_ram = dict(after_ram)
        for addr in range(0x3010, 0x3018): final_ram[addr] = 0
        final = live.copy()
        final[1], final[2], final[6], final[8], final[9] = 0x22222222, 0x1010, 0x44444444, 0x11111111, 0x33333333
        final[10], final[11], final[15] = 0x42, 2, 0x40000
        expected = [
            ('step',0x90cc), ('step',0x90ce), ('step',0x90d2),
            ('step',0x90d4), ('attempt',0x90d4,'read',0x3014,4,None), ('success',0x90d4,'read',7),
            ('step',0x90d6), ('step',0x90d8),
            ('step',0x90dc), ('attempt',0x90dc,'read',0x40068,4,None), ('success',0x90dc,'read',0x1235),
            ('step',0x90de), ('provider-in',0x1234,snapshot(before,ram)),
            ('provider-out',0x90e0,True,snapshot(live,after_ram)),
            ('step',0x90e0), ('step',0x90e2), ('step',0x90e6), ('step',0x90e8),
            ('step',0x90ec), ('attempt',0x90ec,'read',0x1008,4,None), ('success',0x90ec,'read',0x11111111),
            ('step',0x90ee), ('attempt',0x90ee,'read',0x100c,4,None), ('success',0x90ee,'read',0x22222222),
            ('step',0x90f0), ('step',0x90f2), ('attempt',0x90f2,'read',0x20a6,1,None), ('success',0x90f2,'read',0x42),
            ('step',0x90f6), ('step',0x90f8), ('step',0x90fa),
            ('step',0x90fe), ('attempt',0x90fe,'write',0x3010,4,0), ('success',0x90fe,'write',0),
            ('step',0x9102), ('attempt',0x9102,'write',0x3014,4,0), ('success',0x9102,'write',0),
            ('step',0x9106), ('attempt',0x9106,'read',0x4005c,4,None), ('success',0x9106,'read',0x44444444),
            ('step',0x910a), ('attempt',0x910a,'read',0x1004,4,None), ('success',0x910a,'read',0x33333333),
            ('step',0x910c), ('end',0,0x910e,snapshot(final,final_ram)),
        ]
        self.assertEqual(reference(self.code, regs, ram, live, 'return'), expected)
        for lang in ('c', 'c++'):
            for opt in ('0', '2'):
                with self.subTest(lang=lang, opt=opt):
                    self.assertEqual(observed(self.libs['good', lang, opt], regs, ram, live, 'return'), expected)

if __name__ == '__main__': unittest.main()
