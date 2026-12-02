#!/usr/bin/env python3
"""Pinned, deliberately finite instruction oracle versus host C and C++ projection."""
import ctypes as C
import hashlib
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
MASK = 0xffffffff
# Address-bound exact instruction encodings. This is intentionally not a general decoder.
OPS = [(0x13052,'b7070400','lui5'), (0x13056,'fc47','slot'),
 (0x13058,'6d71','frame'), (0x1305a,'23261110','save'),
 (0x1305e,'0a85','a0sp'), (0x13060,'13060010','len'),
 (0x13064,'9795ff1f','auipc'), (0x13068,'93850563','addi1'),
 (0x1306c,'8297','call0'), (0x1306e,'37750708','lui0'),
 (0x13072,'8a85','a1sp'), (0x13074,'13050560','addi0'),
 (0x13078,'ef603fb9','call1'), (0x1307c,'8320c110','restore'),
 (0x13080,'5161','unframe'), (0x13082,'8280','ret')]

def need(ok, msg):
    if not ok: raise RuntimeError(msg)

def check_image(image):
    need(len(image) == 76800, 'BIN length mismatch')
    need(hashlib.sha256(image).hexdigest() == SHA, 'BIN SHA mismatch')
    code = image[0x13052-0x8000:0x13084-0x8000]
    check_code(code)
    return code

def check_code(code):
    for pc, raw, _ in OPS:
        b = bytes.fromhex(raw); off = pc-0x13052
        need(code[off:off+len(b)] == b, 'unsupported opcode at %x' % pc)
    need(sum(len(bytes.fromhex(raw)) for _,raw,_ in OPS) == len(code), 'unexpected code size')

class Machine(C.Structure): pass
P = C.POINTER(Machine)
LOAD = C.CFUNCTYPE(C.c_int,P,C.c_uint32,C.POINTER(C.c_uint32))
STORE = C.CFUNCTYPE(C.c_int,P,C.c_uint32,C.c_uint32)
CALL = C.CFUNCTYPE(C.c_int,P,C.c_uint)
Machine._fields_ = [('r',C.c_uint32*32),('pc',C.c_uint32),('context',C.c_void_p),('load32',LOAD),('store32',STORE),('call',CALL)]

class World:
    def __init__(self, regs, memory, scenario):
        self.m = Machine(); self.m.r[:] = regs; self.mem = dict(memory)
        self.events = []; self.scenario = scenario
        self.load_cb = LOAD(self.load); self.store_cb = STORE(self.store); self.call_cb = CALL(self.call)
        self.m.load32 = self.load_cb; self.m.store32 = self.store_cb; self.m.call = self.call_cb
    def read(self, address):
        if address & 3 or any(((address+i)&MASK) not in self.mem for i in range(4)): return None
        return sum(self.mem[(address+i)&MASK] << (8*i) for i in range(4))
    def write(self, address, value):
        if address & 3 or any(((address+i)&MASK) not in self.mem for i in range(4)): return False
        for i in range(4): self.mem[(address+i)&MASK] = (value >> (8*i)) & 255
        return True
    def load(self, p, address, out):
        if self.scenario == 'x0-fail-restore' and address != 0x4004c:
            del self.mem[address]
        value = self.read(address); self.events.append(('read',address,value))
        if self.scenario in (('x0-load','x0-fail-load') if address == 0x4004c else ('x0-restore','x0-fail-restore')): self.m.r[0] = 1
        if value is None: return 0
        out[0] = value; return 1
    def store(self, p, address, value):
        ok = self.write(address,value); self.events.append(('write',address,value,ok))
        if self.scenario in ('x0-store','x0-fail-store'): self.m.r[0] = 1
        return int(ok)
    def call(self, p, which):
        m = self.m; s = self.scenario
        self.events.append(('call',which,m.pc,tuple(m.r)))
        if s == 'x0-call%d' % which:
            m.r[0] = 1
            return 0  # violation takes precedence even over callback failure
        if (s == 'no-return' and which == 0) or (s == 'no-return-second' and which == 1): return 0
        # Deliberately non-ABI-preserving synthetic effects, including the live SP.
        if which == 0:
            m.r[12] = 0x12345678; m.r[15] = 0x87654321
            if s in ('live-sp','invalid-restore'): m.r[2] = (m.r[2] + (4 if s == 'live-sp' else 0x10000)) & MASK
            if s == 'combined':
                m.r[2] += 4
                m.r[1] = 0xabcdef01; m.pc = 0xdeadbeef; m.r[18] = 0x31415926
                addr = m.r[2] + 268
                need(self.write(addr, 0x76543211), 'combined RA write failed')
                self.events.append(('callee-write',addr,0x76543211))
                self.mem[0x2000c695] = 0xaa
                self.mem[0x2000cef5] = 0xbb
                self.events.append(('callee-bytes',0x2000c695,0xaa,0x2000cef5,0xbb))
            if s == 'alias':
                addr = (m.r[2] + 268) & MASK
                need(self.write(addr, 0xdecafbad), 'synthetic alias write failed')
                self.events.append(('callee-write',addr,0xdecafbad))
        else:
            m.r[10] = 0xfedcba98
            if s == 'second-live-sp': m.r[2] = (m.r[2] + 4) & MASK
            if s == 'second-alias':
                addr = (m.r[2] + 268) & MASK
                need(self.write(addr, 0x01234567), 'synthetic second alias write failed')
                self.events.append(('callee-write',addr,0x01234567))
        return 1
    def snapshot(self, result):
        return result, tuple(self.m.r), self.m.pc, self.mem, self.events

def oracle(code, w):
    check_code(code); m = w.m; r = m.r
    if r[0]: return 4
    for pc, raw, op in OPS:
        if op == 'lui5': r[15] = 0x40000
        elif op == 'slot':
            val = C.c_uint32()
            ok = w.load(None,r[15]+76,C.pointer(val))
            if r[0]: return 4
            if not ok: return 1
            r[15] = val.value
        elif op == 'frame': r[2] = (r[2]-272)&MASK
        elif op == 'save':
            ok = w.store(None,(r[2]+268)&MASK,r[1])
            if r[0]: return 4
            if not ok: return 2
        elif op == 'a0sp': r[10] = r[2]
        elif op == 'len': r[12] = 256
        elif op == 'auipc': r[11] = (pc + 0x1fff9000)&MASK
        elif op == 'addi1': r[11] = (r[11]+1584)&MASK
        elif op == 'call0':
            r[1] = pc+2; m.pc = r[15]&~1
            ok = w.call(None,0)
            if r[0]: return 4
            if not ok: return 3
        elif op == 'lui0': m.pc = pc; r[10] = 0x08077000
        elif op == 'a1sp': r[11] = r[2]
        elif op == 'addi0': r[10] += 1536
        elif op == 'call1':
            r[1] = pc+4; m.pc = 0x9c0a
            ok = w.call(None,1)
            if r[0]: return 4
            if not ok: return 3
        elif op == 'restore':
            m.pc = pc; val = C.c_uint32()
            ok = w.load(None,(r[2]+268)&MASK,C.pointer(val))
            if r[0]: return 4
            if not ok: return 1
            r[1] = val.value
        elif op == 'unframe': r[2] = (r[2]+272)&MASK
        elif op == 'ret': m.pc = r[1]&~1; return 0
    raise RuntimeError('missing return')

def make_world(seed, scenario):
    rng = random.Random(seed); regs = [rng.getrandbits(32) for _ in range(32)]; regs[0] = 0
    regs[2] = 0x2000d001 if scenario == 'unaligned-save' else 0x2000d000; regs[1] = rng.getrandbits(32)
    if scenario == 'x0-entry': regs[0] = 1
    mem = {a:rng.randrange(256) for a in range(0x2000c000,0x2000d100)}
    mem.update({0x4004c:0x35,0x4004d:0x12,0x4004e:0x05,0x4004f:0})
    if scenario in ('live-sp','second-live-sp'):
        mem.update({0x2000d000:0x78,0x2000d001:0x56,0x2000d002:0x34,0x2000d003:0x12})
    if scenario in ('invalid-slot','x0-fail-load'): del mem[0x4004c]
    if scenario in ('invalid-save','x0-fail-store'): del mem[0x2000cffc]
    return World(regs,mem,scenario)

def compare(fn, code, scenario, seed):
    a = make_world(seed,scenario); b = make_world(seed,scenario)
    expected = a.snapshot(oracle(code,a)); actual = b.snapshot(fn(C.byref(b.m)))
    if expected != actual: raise RuntimeError('differential mismatch scenario=%s seed=%d' % (scenario,seed))

def compile_library(tmp, lang, mutant):
    vc = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
    source = HERE / 'projection.c'
    if mutant:
        text = source.read_text(encoding='utf8')
        old, new = {'a1': ('0x2000c694u','0x2000a694u'), 'restore': ('m->r[SP] + 268u, &value','m->r[SP] + 264u, &value'), 'second-sp': ('m->r[A1] = m->r[SP];','m->r[A1] = m->r[SP] + 4u;'), 'cached-sp': ('m->r[A1] = m->r[SP];','m->r[A1] = cached_sp;')}[mutant]
        need(text.count(old) == 1, 'mutation anchor missing or ambiguous')
        text = text.replace(old,new)
        if mutant == 'cached-sp':
            anchor = '    m->r[A0] = m->r[SP];'
            need(text.count(anchor) == 1, 'cached SP anchor missing or ambiguous')
            text = text.replace(anchor, '    uint32_t cached_sp = m->r[SP];\n'+anchor)
        source = Path(tmp) / ('mutant_'+lang+'_'+mutant+'.c'); source.write_text(text,encoding='utf8')
    name = lang + ('_'+mutant if mutant else '')
    dll = Path(tmp)/(name+'.dll'); obj = Path(tmp)/(name+'.obj'); lib = Path(tmp)/(name+'.lib')
    flags = '/TC /std:c11' if lang == 'c' else '/TP /std:c++17'
    # /EXPORT aliases the C++ decorated symbol explicitly where necessary.
    export = 'writer_13052' if lang == 'c' else '?writer_13052@@YAHPEAUMachine@@@Z'
    cmd = 'call "%s" >nul && cl /nologo /W4 /WX /LD %s /Fo"%s" /Fe"%s" "%s" /link /IMPLIB:"%s" /EXPORT:%s' % (vc,flags,obj,dll,source,lib,export)
    env = os.environ.copy(); env['TEMP'] = env['TMP'] = str(tmp)
    result = subprocess.run(cmd,shell=True,cwd=tmp,env=env,capture_output=True,timeout=60)
    need(result.returncode == 0, 'compile failed: '+repr(result.stdout)+repr(result.stderr))
    library = C.CDLL(str(dll)); fn = getattr(library,export); fn.argtypes = [P]; fn.restype = C.c_int
    return library,fn

def run():
    image = BIN.read_bytes(); code = check_image(image)
    for changed in (image[:-1], image[:10] + bytes([image[10] ^ 1]) + image[11:]):
        try: check_image(changed)
        except RuntimeError: pass
        else: raise RuntimeError('image pin accepted altered image')
    for i in range(len(code)):
        bad = bytearray(code); bad[i] ^= 1
        try: check_code(bad)
        except RuntimeError: pass
        else: raise RuntimeError('decoder accepted mutated byte %d' % i)
    scenarios = ('normal','alias','second-alias','live-sp','second-live-sp','combined','invalid-slot','invalid-save','unaligned-save','invalid-restore','no-return','no-return-second','x0-entry','x0-load','x0-store','x0-call0','x0-call1','x0-restore','x0-fail-load','x0-fail-store','x0-fail-restore')
    # Independent concrete seam expectations catch common-mode mistakes.
    w = make_world(0,'normal'); initial_ra = w.m.r[1]; result = oracle(code,w)
    need(result == 0 and w.m.r[1] == initial_ra and w.m.r[2] == 0x2000d000, 'normal restore')
    calls = [e for e in w.events if e[0] == 'call']
    need(len(calls) == 2 and calls[0][2] == 0x51234 and calls[0][3][10:13] == (0x2000cef0,0x2000c694,256), 'first seam')
    need(calls[1][2] == 0x9c0a and calls[1][3][10:13] == (0x08077600,0x2000cef0,0x12345678), 'second seam')
    for scenario, expected in [('invalid-slot',1),('invalid-save',2),('unaligned-save',2),('invalid-restore',1),('no-return',3),('no-return-second',3)]:
        w = make_world(0,scenario); need(oracle(code,w) == expected, scenario+' status')
    for scenario, ra in [('alias',0xdecafbad),('second-alias',0x01234567)]:
        w = make_world(0,scenario); need(oracle(code,w) == 0 and w.m.r[1] == ra, scenario+' RA')
    for scenario in ('x0-entry','x0-load','x0-store','x0-call0','x0-call1','x0-restore'):
        w = make_world(0,scenario); need(oracle(code,w) == 4 and w.m.r[0] == 1, scenario+' violation')
    # Literal expectations are independent of the oracle and shared provider implementation.
    def check_live(w, scenario):
        calls = [e for e in w.events if e[0] == 'call']
        second_sp = 0x2000cef4 if scenario in ('live-sp','combined') else 0x2000cef0
        final_sp = 0x2000d004
        ra = 0x76543211 if scenario == 'combined' else 0x12345678
        need(w.read(0x2000d000) == ra, scenario+' RAM')
        need(len(calls) == 2 and calls[1][2] == 0x9c0a and calls[1][3][2] == second_sp and calls[1][3][11] == second_sp, scenario+' second call')
        need(w.m.r[2] == final_sp and w.m.r[1] == ra and w.m.pc == (ra & ~1), scenario+' restore state')
        need([e[0] for e in w.events] == (['read','write','call','callee-write','callee-bytes','call','read'] if scenario == 'combined' else ['read','write','call','call','read']), scenario+' event order')
        need(w.events[-1] == ('read',0x2000d000,ra), scenario+' restore event')
        if scenario == 'combined':
            need(w.events[3:5] == [('callee-write',0x2000d000,0x76543211),('callee-bytes',0x2000c695,0xaa,0x2000cef5,0xbb)], 'combined provider events')
            need(w.mem[0x2000c695] == 0xaa and w.mem[0x2000cef5] == 0xbb and w.read(0x2000d000) == 0x76543211 and w.m.r[18] == 0x31415926, 'combined RAM/registers')
    def check_alias(w, result, scenario, initial_ra):
        ra = 0xdecafbad if scenario == 'alias' else 0x01234567
        need(result == 0 and w.m.r[1] == ra and w.m.pc == (ra & ~1) and w.m.r[2] == 0x2000d000, scenario+' state')
        need(w.read(0x2000cffc) == ra, scenario+' RAM')
        events = w.events
        need([e[0] for e in events] == (['read','write','call','callee-write','call','read'] if scenario == 'alias' else ['read','write','call','call','callee-write','read']), scenario+' order')
        need(events[1] == ('write',0x2000cffc,initial_ra,True) and events[-2 if scenario == 'second-alias' else 3] == ('callee-write',0x2000cffc,ra) and events[-1] == ('read',0x2000cffc,ra), scenario+' memory events')

    def check_stop(w, result, scenario, initial_ra, initial_pc):
        expectations = {
            'invalid-slot': (['read'], ('read',0x4004c,None), 0x2000d000, initial_ra, initial_pc),
            'invalid-save': (['read','write'], ('write',0x2000cffc,initial_ra,False), 0x2000cef0, initial_ra, initial_pc),
            'no-return': (['read','write','call'], None, 0x2000cef0, 0x1306e, 0x51234),
            'no-return-second': (['read','write','call','call'], None, 0x2000cef0, 0x1307c, 0x9c0a),
            'invalid-restore': (['read','write','call','call','read'], ('read',0x2001cffc,None), 0x2001cef0, 0x1307c, 0x1307c),
            'x0-fail-load': (['read'], ('read',0x4004c,None), 0x2000d000, initial_ra, initial_pc),
            'x0-fail-store': (['read','write'], ('write',0x2000cffc,initial_ra,False), 0x2000cef0, initial_ra, initial_pc),
            'x0-call0': (['read','write','call'], None, 0x2000cef0, 0x1306e, 0x51234),
            'x0-call1': (['read','write','call','call'], None, 0x2000cef0, 0x1307c, 0x9c0a),
            'x0-fail-restore': (['read','write','call','call','read'], ('read',0x2000cffc,None), 0x2000cef0, 0x1307c, 0x1307c),
        }
        order, last, sp, ra, pc = expectations[scenario]
        status = {'invalid-slot':1, 'invalid-save':2, 'invalid-restore':1, 'no-return':3, 'no-return-second':3}.get(scenario,4)
        need(result == status and w.m.r[0] == (1 if status == 4 else 0) and w.m.r[2] == sp and w.m.r[1] == ra and w.m.pc == pc, scenario+' stop state')
        need([e[0] for e in w.events] == order and (last is None or w.events[-1] == last), scenario+' stop events')
        if scenario not in ('invalid-slot','invalid-save','x0-fail-load','x0-fail-store','x0-fail-restore'):
            need(w.read(0x2000cffc) == initial_ra, scenario+' saved RAM')

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        libs = []
        for lang in ('c','cpp'):
            lib,fn = compile_library(tmp,lang,False); libs.append(lib)
            for scenario in scenarios:
                for seed in range(20): compare(fn,code,scenario,seed)
            for execute in (lambda w: oracle(code,w), lambda w: fn(C.byref(w.m))):
                for scenario in ('live-sp','second-live-sp','combined'):
                    w = make_world(0,scenario); need(execute(w) == 0, scenario+' status'); check_live(w,scenario)
                for scenario in ('alias','second-alias'):
                    w = make_world(0,scenario); initial_ra = w.m.r[1]
                    result = execute(w); check_alias(w,result,scenario,initial_ra)
                for scenario in ('invalid-slot','invalid-save','invalid-restore','no-return','no-return-second','x0-fail-load','x0-fail-store','x0-call0','x0-call1','x0-fail-restore'):
                    w = make_world(0,scenario); initial_ra, initial_pc = w.m.r[1], w.m.pc
                    result = execute(w); check_stop(w,result,scenario,initial_ra,initial_pc)
            for mutant in ('a1','restore','second-sp','cached-sp'):
                lib,bad = compile_library(tmp,lang,mutant); libs.append(lib)
                try: compare(bad,code,'live-sp' if mutant == 'cached-sp' else 'normal',0)
                except RuntimeError as e:
                    need('differential mismatch' in str(e), 'unexpected negative failure')
                else: raise RuntimeError(lang+' '+mutant+' mutant escaped differential')
            print(lang+': %d differential cases passed; 4 projection mutants rejected' % (20*len(scenarios)))
    print('BIN hash/length and %d per-byte opcode mutations rejected' % len(code))

if __name__ == '__main__':
    try: run()
    except Exception as exc:
        print('FAIL:',exc,file=sys.stderr); sys.exit(1)
