#!/usr/bin/env python3
"""Offline, bounded composition of existing instruction projections and C models."""
import sys
sys.dont_write_bytecode = True
import ctypes as C
import hashlib
import importlib.util
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DISPATCH = HERE.parent / 'v4160-record-dispatch-entry-next'
BANK = HERE.parent / 'v4160-peripheral-bank-next'
sys.path.insert(0, str(DISPATCH))
import test as entry
import test_81aa as getter
import test_next_12a14 as nxt
import test_predicate_821e as pred
import test_after_821e as after
import test_after_provider_12a50 as provider
import test_return_restore_next as restore
import trace_fixtures

spec = importlib.util.spec_from_file_location('full_composition', BANK / 'full_composition_test.py')
writer = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = writer
spec.loader.exec_module(writer)
need = entry.require
MASK = entry.MASK


def execute(image, libs, scenario, mutation=None):
    """Each run has one RAM map and chronologically ordered trace; libs=None is oracle."""
    actual = libs is not None
    mem = dict(scenario['seed'])
    trace = []
    def access(addr, width, write=0, value=0):
        ev = []
        value = after.access(mem, ev, addr, width, write, value)
        trace.append(('W' if write else 'R', addr & MASK, width, value))
        return value
    initial = (scenario['sp'] + 48 & MASK, 0x11223344, 0x55667789, scenario['record'])
    if actual:
        @entry.CALLBACK
        def store(_, a, w, v): access(a, w, 1, v)
        state = entry.State(*initial, 0x12a08)
        libs[0].entry(C.byref(state), store, None)
        e = tuple(getattr(state, x) for x in ('sp','s0','ra','a0','pc'))
    else:
        ev = []
        e, ev = entry.oracle(entry.EXPECTED, initial, mem)
        trace.extend(('W', a, w, v) for a,w,v in ev)
    need(e == (scenario['sp'], scenario['record'], 0x12a14, scenario['record'], 0x81aa), 'entry boundary')
    gp = scenario['gp']
    if actual:
        @getter.LOAD
        def load(_, a): return access(a, 1)
        s = getter.State(gp, e[2], e[3], e[4])
        libs[1].getter_81aa(C.byref(s), load, None)
        g = (s.gp, s.ra, s.a0, s.pc)
    else:
        g = (gp, e[2], access(gp+167, 1), e[2] & ~1)
    before = (e[0], e[1], g[1], gp, g[2], 0, 0, g[3])
    if actual:
        @nxt.READ
        def read16(_, a): return access(a, 2)
        s = nxt.State(*before); libs[2].next_12a14(C.byref(s), read16, None)
        q = tuple(getattr(s, n) for n,_ in nxt.State._fields_)
    else:
        q, ev = nxt.oracle(nxt.EXPECTED, before, mem)
        trace.extend(('R', a, 2, v) for _, a, v in ev)
    need((q[4], q[1], q[2], q[7]) == (0, scenario['record'], 0x12a26, 0x821e), 'predicate call boundary')
    pin = (gp, q[2], q[4], q[5], q[6], q[7])
    if actual:
        @pred.READ
        def rd(_, a, w): return access(a, w)
        s = pred.State(*pin); libs[3].predicate_821e(C.byref(s), rd, None)
        p = tuple(getattr(s, n) for n,_ in pred.State._fields_)
    else:
        p, ev = pred.oracle(pred.decode(image[0x21e:0x248]), pin, mem)
        trace.extend(('R', a, w, v) for a,w,v in ev)
    need((p[2], p[-1]) == (1, 0x12a26), 'predicate must choose active path')
    before = (q[0], q[1], p[1], p[2], 0, 0, p[4], p[5])
    if actual:
        @after.MEM
        def cb(_, a, w, wr, v): return access(a, w, wr, v)
        s = after.State(*before); libs[4].after_821e(C.byref(s), cb, None)
        a = tuple(getattr(s, n) for n,_ in after.State._fields_)
    else:
        events = []
        a, events = after.oracle(after.decode(image), before, mem)
        trace.extend(('W' if wr else 'R', addr, w, v) for addr,w,wr,v in events)
    need(a[2] == 0x12a50 and a[-1] == 0x12345678, 'untagged indirect boundary')
    # An external indirect provider is not modeled. Its normal return and selected
    # register preservation are explicitly synthetic. Optional writes model its effects.
    for addr, width, value in scenario.get('injected', []): access(addr, width, 1, value)
    r = [0] * 32
    for reg, value in zip((2,8,1,10,11,12,15), a[:7]): r[reg] = value
    r[16] = scenario['a6']
    if actual:
        @provider.MEM
        def pm(_, addr, width, wr, value): return access(addr,width,wr,value)
        s = provider.State((C.c_uint32*32)(*r), 0x12a50)
        libs[5].after_provider_12a50(C.byref(s), pm, None)
        regs, pc = tuple(s.r), s.pc
    else:
        rows = provider.decode(image[0xaa50:0xaa5e])
        regs, pc, events, _ = provider.execute(rows, r, mem)
        need(not events, 'provider unexpected memory access')
    need((pc, regs[1], regs[10], regs[11], regs[12], regs[16]) ==
         (0x18ca4, 0x12a5e, 0x40006400, (scenario['sp']+12)&MASK, a[5], scenario['a6']), 'writer arguments')
    source = regs[11]
    # Existing writer runs on a copied snapshot; publish every resulting byte and
    # trace back into the same logical RAM before restore, including all aliases.
    wl = None if not actual else list(libs[7:12])
    if mutation is not None and mutation[0] < 5: wl[mutation[0]] = mutation[1]
    if wl is not None: writer.configure(wl)
    data = image
    rows = [writer.b.decode_contract(data), writer.n.contract(data), writer.r.contract(data), writer.t.contract(data), writer.p.contract(data)]
    snaps, result, operations, ram = writer.execute(rows, wl, regs[10], source, scenario['statuses'], mem, regs[16])
    mem.clear(); mem.update(ram); trace.extend(operations)
    # Writer exposes only these registers. sp/s0 and the return link are assumed
    # preserved; a0..a6 are projected where available, otherwise unmodeled values
    # are deliberately left at their call-boundary inputs.
    out = list(regs)
    if len(result) == 1: out[10] = result[0]
    else:
        for index, value in enumerate(result, 10): out[index] = value
    before = (out[2], out[8], 0x12a5e, out[10], out[11], out[12], out[15], 0x12a5e)
    if actual:
        @after.MEM
        def rm(_, addr, width, wr, value): return access(addr,width,wr,value)
        s = after.State(*before)
        (mutation[1] if mutation and mutation[0] == 6 else libs[6]).restore_12a5e_next(C.byref(s), rm, None)
        final = tuple(getattr(s, n) for n,_ in after.State._fields_)
    else:
        final, events = after.oracle(after.decode(image), before, mem)
        trace.extend(('W' if wr else 'R', addr, w, v) for addr,w,wr,v in events)
    return (e, g, q, p, a, regs, snaps, result, final, trace, mem)


def scenario(sp, statuses):
    record, gp = 0x2000, 0x3000
    seed = {}
    def put(a, w, v):
        for j in range(w): seed[(a+j)&MASK] = (v >> (8*j)) & 255
    put(record,2,0x1234); put(record+2,1,0x56); put(record+11,1,0)
    put(gp+167,1,1); put(gp+84,4,0x5000); put(0x5004,1,0); put(gp+193,1,2)
    put(0x4004c,4,0x12345679); put(0x40006580,4,3)
    return dict(sp=sp, record=record, gp=gp, seed=seed, statuses=statuses, a6=0xabcdef01)


def run():
    image = entry.BIN.read_bytes()
    need(len(image) == 76800 and hashlib.sha256(image).hexdigest() == entry.PIN, 'BIN pin')
    need(entry.decode(image[0xaa08:0xaa14]) == entry.EXPECTED, 'entry decode')
    need(getter.decode(image[0x1aa:0x1b0]) == [('lbu',10,3,167),('jr',1)], 'getter decode')
    need(nxt.decode(image[0xaa14:0xaa26]) == nxt.EXPECTED, 'next decode')
    need([x[2] for x in pred.decode(image[0x21e:0x248])] == pred.EXPECTED, 'predicate decode')
    need(provider.decode(image[0xaa50:0xaa5e]) == [(0x12a50,4,'lui',10,0x40006000),(0x12a54,2,'addi',11,2,12),(0x12a56,4,'addi',10,10,1024),(0x12a5a,4,'jal',1,0x624a)], 'provider decode')
    cases = [('none',scenario(0x1000,(0,0,0))), ('bank0',scenario(0x1000,(1<<26,))),
             ('bank1',scenario(0x1000,(0,1<<27))), ('alias',scenario(0x4000656c,(1<<26,))),
             ('savealias',scenario(0x40006558,(1<<26,)))]
    cases += [('bank2', scenario(0x1000, (0, 0, 1 << 28)))]
    injected = scenario(0x1000, (0, 0, 0))
    injected['injected'] = [(0x1028, 4, 0xdeadbeef)]
    cases.append(('provider_write', injected))
    fixtures = {'alias': trace_fixtures.ALIAS, 'savealias': trace_fixtures.SAVEALIAS}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        libs = [entry.compile_dll(tmp,False), getter.build(tmp,False), nxt.build(tmp,False), pred.build(tmp,False), after.build(tmp,False), provider.build(tmp,False), restore.build_restore(tmp,False)]
        files = ['bank.c','next_fragment.c','branch_model.c','tail_model.c','pack_model.c']
        libs += [writer.build(Path(tmp), f, False, 'Od') for f in files]
        try:
            for name, case in cases:
                expected = execute(image,None,case)
                got = execute(image,libs,case)
                need(got == expected, 'differential ' + name)
                saved_s0 = {'savealias': 0x46800001, 'provider_write': 0xdeadbeef}.get(name, 0x11223344)
                need(got[8][0:3] == (case['sp']+48 & MASK, saved_s0, 0x55667786 if name == 'savealias' else 0x55667789), 'fixed restore '+name)
                if name in fixtures:
                    need(expected[9] == fixtures[name] and got[9] == fixtures[name], 'fixed full trace '+name)
                if name == 'provider_write':
                    need(got[9][13] == ('W', 0x1028, 4, 0xdeadbeef) and got[9][-1] == ('R', 0x1028, 4, 0xdeadbeef), 'provider write reaches restore')
                    need(execute(image, None, scenario(0x1000, (0, 0, 0)))[8][1] == 0x11223344, 'provider write changes restored s0')
                need(got[8][-1] == (0x55667786 if name == 'savealias' else 0x55667788), 'fixed return '+name)
                need(got[5][10:13] == (0x40006400,(case['sp']+12)&MASK,0x56), 'fixed writer args '+name)
                need(got[7][0] == {'none':4,'bank0':0,'bank1':1,'bank2':2,'alias':0,'savealias':0,'provider_write':4}[name], 'fixed mode '+name)
                if name == 'bank2':
                    need(got[9][13:16] == [('R', 0x40006408, 4, value) for value in (0, 0, 1 << 28)], 'bank2 status sequence')
                if name == 'none':
                    need(got[6] == [('bank',4,3)], 'no-bank stop')
                    need(got[9][-5:-2] == [('R',0x40006408,4,0)]*3, 'no-bank status trace')
                if name == 'alias':
                    need(('R',0x40006580,4,0x00560000) in got[9], 'alias prior stack record')
                    need(('W',0x40006580,4,0) in got[9], 'alias writer update')
                    need(('R',0x40006580,1,0) in got[9], 'alias subsequent read')
                if name == 'savealias':
                    need(('W',0x40006580,4,0x11223344) in got[9], 'entry saved s0')
                    need(('W',0x40006580,4,0) in got[9], 'writer overwrites saved s0')
                    need(got[9][-1] == ('R',0x40006580,4,0x46800001), 'restore reads writer mutation')
                need(('W', (case['sp']+12)&MASK, 4, 0x1234) in got[9], 'fixed stack record')
                if name == 'savealias':
                    need(tuple(got[10].get(0x40006580 + i, 0) for i in range(4)) == (1, 0, 128, 70), 'fixed linked RAM')
                if name == 'none':
                    need(tuple(got[10].get(0x40006580 + i, 0) for i in range(4)) == (3, 0, 0, 0), 'no-bank RAM unchanged')
            # Actually compiled negative models, not edits to the oracle.
            mutant = writer.build(Path(tmp),'bank.c',False,'Od',('#ifdef MUTANT_CACHE','#if 1'))
            try:
                case = dict(cases[2][1]); expected = execute(image,None,case)
                got = execute(image,libs,case,(0,mutant))
                need(expected[9][:14] == got[9][:14] and expected[9][14] == ('R', 0x40006408, 4, 1 << 27) and got[9][14] == ('R', 0x102c, 4, 0x55667789), 'bank mutant missing second status read')
                need(expected[7][0] == 1 and got[7] == (4,), 'bank mutant mode')
            finally: C.windll.kernel32.FreeLibrary(C.c_void_p(mutant._handle))
            mutant = writer.build(Path(tmp),'next_fragment.c',False,'Od',('& UINT32_C(1)','& UINT32_C(0)'))
            try:
                case = cases[1][1]
                expected = execute(image,None,case); got = execute(image,libs,case,(1,mutant))
                need(expected[9][:15] == got[9][:15] and expected[9][15] == ('W', 0x40006580, 4, 1) and got[9][15] == ('W', 0x40006580, 4, 0), 'writer mask mutant first write')
            finally: C.windll.kernel32.FreeLibrary(C.c_void_p(mutant._handle))
            mutant = restore.build_restore(tmp,False,True)
            try:
                case = cases[0][1]
                expected = execute(image,None,case); got = execute(image,libs,case,(6,mutant))
                need(expected[9][:17] == got[9][:17] and expected[9][17] == ('R', 0x1028, 4, 0x11223344) and got[9][17] == ('R', 0x102c, 4, 0x55667789), 'restore mutant read offset')
                need(expected[8][1] == 0x11223344 and got[8][1] == 0x55667789, 'restore mutant s0')
            finally: C.windll.kernel32.FreeLibrary(C.c_void_p(mutant._handle))
        finally:
            for lib in libs: C.windll.kernel32.FreeLibrary(C.c_void_p(lib._handle))
    print('PASS: seven pinned stitched dispatcher/writer/restore cases; three targeted compiled mutations detected')

if __name__ == '__main__': run()
