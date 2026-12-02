#!/usr/bin/env python3
"""Synthetic successful-access check for the extra-reserved-register trial.

Uses the existing exact-encoding interpreter and a handwritten operation oracle;
not a general CPU, interrupt, trap, compiler-trust, or hardware test.
"""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import probe
import trace

EXPECTED=bytes.fromhex('371702401c4f99c15d8d21a01345f5ff7d8d08cf8280')
ADDRESS=0x40021018
MASK=0xffffffff

def require(ok,msg):
    if not ok: raise ValueError(msg)

def check_case(image,code,mask,enable,old):
    regs=[0]*32; regs[1]=0x9ad2; regs[10]=mask; regs[11]=enable
    regs[12]=0x12121212; regs[13]=0x13131313
    expected=(old|mask) if enable else (old & (~mask&MASK))
    for variant in (None,code):
        pc,r,mem,events,steps=trace.run(image,0x19124,regs,{ADDRESS:old},candidate=variant,stop=0x9ad2)
        require(pc==0x9ad2 and r[10]==expected and mem[ADDRESS]==expected,'result')
        require((r[12],r[13])==(regs[12],regs[13]),'a2/a3 changed')
        require([(kind,addr,value) for _,kind,addr,value in events]==[('read',ADDRESS,old),('write',ADDRESS,expected)],'MMIO order or value')
        require(steps and len(steps)<20,'execution bound')

def main():
    image=probe.BIN.read_bytes(); probe.check_identity(image)
    for name in probe.WINDOWS: probe.check_window(image,name)
    spec=json.loads((probe.ROOT/'experiments/tsl9-irq-initializer/spec-v1.json').read_bytes())
    clang=trace.TOOLS/'clang.exe'
    require(hashlib.sha256(clang.read_bytes()).hexdigest()==spec['tools']['clang.exe'],'compiler identity')
    source=(trace.PRIOR/'candidate.c').read_bytes()
    require(hashlib.sha256(source).hexdigest()=='bbdbd82acd2c6c9c4b39c500934b0c893826d07ce2f793eb391b06a8b081b5c4','candidate identity')
    ELF=runpy.run_path(str(probe.ROOT/spec['reader']))['ELF']
    # Compressed AND a0,a0,a5, specific to this candidate, not a general decoder.
    trace.OPS['7d8d']=('and',10,10,15)
    values=(0,1,0x40,0x80000000,0x55555555,0xffffffff)
    with tempfile.TemporaryDirectory() as temp:
        src=Path(temp)/'candidate.c'; src.write_bytes(source)
        for mode in ('c','cpp'):
            obj=Path(temp)/(mode+'.o')
            result=subprocess.run([str(clang),*spec['flags'][mode],'-ffixed-x12','-ffixed-x13','-c',str(src),'-o',str(obj)],capture_output=True,text=True)
            require(result.returncode==0,'compile '+mode+': '+result.stderr)
            e=ELF(obj); s=e.section('.text.trial_19124'); code=e.data(s)
            require(e.header[0]==1 and e.header[1]==243 and not e.program_headers and not e.relocations,'object identity')
            require([x for x in e.sections if x['flags']&2 and x['size']]==[s] and code==EXPECTED,'candidate code')
            count=0
            for mask in values:
                for enable in (0,1,2,0xffffffff):
                    for old in values:
                        check_case(image,code,mask,enable,old); count+=1
            mutant=bytearray(code); mutant[0]=0
            try: check_case(image,bytes(mutant),1,1,1)
            except ValueError as exc: require('unhandled instruction' in str(exc),'unexpected mutant failure')
            else: raise ValueError('candidate mutant accepted')
            print(mode,count,'synthetic cases PASS; mutated real emitted bytes rejected')
    print('Same successful synthetic read/write values and preserved a2/a3; branch order differs.')
    print('Extra reserved registers are not the formal profile; no physical MMIO, ABI or fault claim.')
if __name__=='__main__': main()
