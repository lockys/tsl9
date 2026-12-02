#!/usr/bin/env python3
"""Small fail-closed RV32 trace for specific original windows; not a general emulator."""
import hashlib
import json
import runpy
import subprocess
import tempfile
from pathlib import Path
import probe

ROOT = probe.ROOT
PRIOR = ROOT / 'experiments/v4160-19124-pure-c-trial'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
MASK = 0xffffffff
# Exact encodings only. Each tuple describes one RV32I/RVC operation.
OPS = {
 '99c5':('beqz',11,14), '99c1':('beqz',11,6), '21a0':('jump',8),
 '37170240':('lui',14,0x40021000), 'b7170240':('lui',15,0x40021000),
 '37160240':('lui',12,0x40021000),
 '1c4f':('load',15,14,24), '984f':('load',14,15,24),
 '5c47':('load',15,14,12), 'd847':('load',14,15,12),
 '1c4b':('load',15,14,16), '984b':('load',14,15,16),
 '144e':('load',13,12,24),
 '08cf':('store',10,14,24), '88cf':('store',10,15,24),
 '48c7':('store',10,14,12), 'c8c7':('store',10,15,12),
 '08cb':('store',10,14,16), '88cb':('store',10,15,16),
 '08ce':('store',10,12,24),
 '5d8d':('or',10,10,15), '798d':('and',10,10,14),
 '558d':('or',10,10,13), '758d':('and',10,10,13),
 '1345f5ff':('not',10,10), '8280':('ret',),
 '8545':('li',11,1), '8145':('li',11,0),
}
WINDOW_RANGES = [(0x9a6a,0x9ad2),(0x19124,0x19142),(0x19160,0x1919c)]
CANDIDATE = bytes.fromhex('37160240144e99c1558d21a01345f5ff758d08ce8280')

def require(c, msg):
    if not c: raise ValueError(msg)

def decode(data, pc, candidate=None):
    require(any(a <= pc < b for a,b in WINDOW_RANGES), 'outside checked windows %#x' % pc)
    if candidate is not None and 0x19124 <= pc < 0x19124+len(candidate):
        raw = candidate[pc-0x19124:pc-0x19124+4]
    else:
        raw = data[pc-probe.BASE:pc-probe.BASE+4]
    require(len(raw) >= 2, 'truncated instruction')
    n = 4 if raw[0] & 3 == 3 else 2
    require(len(raw) >= n, 'truncated instruction')
    raw = raw[:n]; h = raw.hex(); word = int.from_bytes(raw,'little')
    if h in OPS: return raw, OPS[h]
    if n == 4 and word & 0x7f == 0x6f:
        imm = ((word >> 31) << 20) | (((word >> 12) & 255) << 12) | (((word >> 20) & 1) << 11) | (((word >> 21) & 1023) << 1)
        if imm & (1 << 20): imm -= 1 << 21
        return raw, ('jal',(word >> 7) & 31,(pc + imm) & MASK)
    if n == 4 and word & 0x707f == 0x13:
        rd=(word>>7)&31; rs=(word>>15)&31; imm=word>>20
        if imm & 0x800: imm -= 4096
        return raw, ('addi',rd,rs,imm)
    raise ValueError('unhandled instruction %#x %s' % (pc,h))

def run(data, pc, regs, mem, candidate=None, stop=None, limit=200):
    r=regs.copy(); m=mem.copy(); events=[]; steps=[]
    for _ in range(limit):
        if stop is not None and pc == stop: return pc,r,m,events,steps
        raw, op = decode(data,pc,candidate)
        old=pc; pc+=len(raw); k=op[0]
        if k=='beqz':
            if r[op[1]] == 0: pc=old+op[2]
        elif k=='jump': pc=old+op[1]
        elif k=='lui' or k=='li': r[op[1]]=op[2]
        elif k=='load':
            a=(r[op[2]]+op[3]) & MASK; require(a in m,'unmapped read %#x' % a)
            r[op[1]]=m[a]; events.append((old,'read',a,m[a]))
        elif k=='store':
            a=(r[op[2]]+op[3]) & MASK; require(a in m,'unmapped write %#x' % a)
            m[a]=r[op[1]]; events.append((old,'write',a,m[a]))
        elif k=='or': r[op[1]]=r[op[2]]|r[op[3]]
        elif k=='and': r[op[1]]=r[op[2]]&r[op[3]]
        elif k=='not': r[op[1]]=(~r[op[2]])&MASK
        elif k=='addi': r[op[1]]=(r[op[2]]+op[3])&MASK
        elif k=='jal':
            require(op[1] == 1 and op[2] in (0x19124,0x19160,0x1917e), 'unexpected call')
            r[op[1]]=pc; pc=op[2]
        elif k=='ret': pc=r[1]&~1
        else: raise ValueError('internal operation')
        r[0]=0
        steps.append((old,raw.hex(),op,pc,r[10],r[11],r[12],r[13]))
    raise ValueError('step limit')

# Manually specified event oracle, including the exact instruction PC. The
# first helper differs in both layout and input branch; the remaining events
# are identical for all cases. No expected value is derived from the trace.
TAIL_EVENTS = [
    (0x19184,'read', 0x40021010,0xabcdef01),
    (0x19188,'write',0x40021010,0xabcdef27),
    (0x19190,'read', 0x40021010,0xabcdef27),
    (0x19198,'write',0x40021010,0xabcdef01),
    (0x19166,'read', 0x4002100c,0x12345678),
    (0x1916a,'write',0x4002100c,0x1234567d),
    (0x19172,'read', 0x4002100c,0x1234567d),
    (0x1917a,'write',0x4002100c,0x12345650),
]
FIRST_EVENTS = {
    (False,0): [(0x19136,'read',0x40021018,0x13579bdf),(0x1913e,'write',0x40021018,0x13579b9f)],
    (False,1): [(0x1912a,'read',0x40021018,0x13579bdf),(0x1912e,'write',0x40021018,0x13579bdf)],
    (True,0): [(0x19128,'read',0x40021018,0x13579bdf),(0x19136,'write',0x40021018,0x13579b9f)],
    (True,1): [(0x19128,'read',0x40021018,0x13579bdf),(0x19136,'write',0x40021018,0x13579bdf)],
}

def check_events(events, candidate, enable):
    require(events == FIRST_EVENTS[(candidate,enable)] + TAIL_EVENTS, 'event oracle')

def rejected(label, fn, expected):
    try: fn()
    except ValueError as exc:
        require(str(exc) == expected, label+' wrong rejection: '+str(exc))
        print('negative rejected:',label, str(exc))
    else: raise ValueError(label+' accepted')

def built_candidates():
    spec=json.loads((ROOT/'experiments/tsl9-irq-initializer/spec-v1.json').read_bytes())
    prior=runpy.run_path(str(PRIOR/'probe.py'))
    ELF=runpy.run_path(str(ROOT/spec['reader']))['ELF']
    clang=TOOLS/'clang.exe'
    require(hashlib.sha256(clang.read_bytes()).hexdigest()==spec['tools']['clang.exe'],'compiler identity')
    source=(PRIOR/'candidate.c').read_bytes()
    require(hashlib.sha256(source).hexdigest()=='bbdbd82acd2c6c9c4b39c500934b0c893826d07ce2f793eb391b06a8b081b5c4','candidate source identity')
    with tempfile.TemporaryDirectory() as td:
        td=Path(td); src=td/'candidate.c'; src.write_bytes(source)
        for mode in ('c','cpp'):
            obj=td/(mode+'.o')
            p=subprocess.run([str(clang),*spec['flags'][mode],'-c',str(src),'-o',str(obj)],capture_output=True,text=True)
            require(p.returncode==0,'compile '+mode+': '+p.stderr)
            e=prior['check_candidate'](obj,ELF)
            raw=e.data(e.section('.text.trial_19124'))
            require(raw==CANDIDATE,'candidate machine code')
            print('real ELF',mode,'code',raw.hex())
            yield mode,raw

def main():
    data=probe.BIN.read_bytes(); probe.check_identity(data)
    for name in probe.WINDOWS: probe.check_window(data,name)
    # Decode every instruction byte in both full leaf windows, including both branches.
    for name in ('helper','leaf_19160','leaf_1917e'):
        a,h=probe.WINDOWS[name]; end=a+len(bytes.fromhex(h)); pc=a
        while pc < end:
            raw,op=decode(data,pc)
            print('decode',name,'%#x'%pc,raw.hex(),op)
            # Explicit destination coverage; stores/branches/returns write no GPR.
            if op[0] in ('lui','load','or','and','not','li','addi'):
                require(op[1] not in (12,13),name+' writes a2/a3')
            pc += len(raw)
        require(pc==end,name+' instruction boundary')
    # Mutate a reached instruction and execute the real caller path through run().
    mutant=bytearray(data); mutant[0x19124-probe.BASE:0x19126-probe.BASE]=b'\x00\x00'
    rejected('unknown instruction on caller path',
             lambda: run(mutant,0x9a6a,[0]*32,{},stop=0x9a96),
             'unhandled instruction 0x19124 0000')
    # Both leaf paths, no assumption on preservation other than actual decoded operations.
    mem={0x4002100c:0x12345678,0x40021010:0xabcdef01,0x40021018:0x13579bdf}
    for a,addr in ((0x19160,0x4002100c),(0x1917e,0x40021010)):
        for enable in (0,1):
            r=[0]*32; r[1]=0x9000; r[10]=0x202; r[11]=enable; r[12]=0x12121212; r[13]=0x13131313
            pc,rr,mm,ev,steps=run(data,a,r,mem,stop=0x9000)
            value=(mem[addr]|0x202) if enable else (mem[addr]&~0x202)
            require(pc==0x9000 and rr[12:14]==r[12:14] and mm[addr]==value and len(ev)==2,'leaf result')
            print('leaf',hex(a),'enable',enable,'events',ev,'return a2/a3',list(map(hex,rr[12:14])))
    for mode,code in built_candidates():
        for enable in (0,1):
            regs=[0]*32; regs[8]=0x10; regs[9]=0x20; regs[10]=0x40; regs[11]=enable; regs[12]=0x12121212; regs[13]=0x13131313
            orig=run(data,0x9a6a,regs,mem,stop=0x9a96); cand=run(data,0x9a6a,regs,mem,code,stop=0x9a96)
            require(orig[0]==cand[0] and orig[0]==0x9a96,'actual stop address: %#x %#x'%(orig[0],cand[0]))
            require(orig[1][12:14]==regs[12:14] and cand[1][12:14]==[0x40021000,mem[0x40021018]],'register divergence')
            require(orig[2]==cand[2], 'final synthetic MMIO state')
            check_events(orig[3],False,enable); check_events(cand[3],True,enable)
            # The same incorrect ordering in both results would pass equality-only checking.
            om=orig[3].copy(); cm=cand[3].copy()
            om[2],om[3]=om[3],om[2]; cm[2],cm[3]=cm[3],cm[2]
            require([e[1:] for e in om]==[e[1:] for e in cm], 'common mutant setup')
            rejected('common event-order original',lambda: check_events(om,False,enable),'event oracle')
            rejected('common event-order candidate',lambda: check_events(cm,True,enable),'event oracle')
            # Replace actual candidate ELF bytes at its entry with jal ra,+4.
            # It must decode from this overlay, not the original BIN instruction.
            jal_mutant=bytes.fromhex('ef004000')+code[4:]
            raw,op=decode(data,0x19124,jal_mutant)
            require(raw.hex()=='ef004000' and op==('jal',1,0x19128),'candidate JAL decode')
            rejected('candidate JAL on caller path',
                     lambda: run(data,0x9a6a,regs,mem,jal_mutant,stop=0x9a96),
                     'unexpected call')
            require(orig[4][0][0] == 0x9a6a and cand[4][0][0] == 0x9a6a, 'real caller entry')
            print('explicit stop before:',hex(orig[0]),data[orig[0]-probe.BASE:orig[0]-probe.BASE+4].hex())
            for label,result in (('original',orig),('candidate',cand)):
                print('TRACE',mode,'enable',enable,label)
                for step in result[4]: print(' ',step)
                print('events',result[3]); print('stop',hex(result[0]),'a2/a3',list(map(hex,result[1][12:14])))
    print('PASS bounded synthetic trace; explicit stop above; no ABI/device claim')
if __name__=='__main__': main()
