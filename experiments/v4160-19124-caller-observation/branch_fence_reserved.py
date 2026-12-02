#!/usr/bin/env python3
"""Extra a1-a3-reserved branch-fence trial, with bounded successful MMIO model.

The extra flags are not the formal profile. Uses the local exact-encoding trace;
no device, trap, asynchronous interrupt or complete ABI is modeled.
"""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import probe
import trace

CODE=bytes.fromhex('91c537170240184f598d39a037170240184f1345f5ff798d3717024008cf8280')
ADDRESS=0x40021018
MASK=0xffffffff

def require(value,message):
    if not value: raise ValueError(message)

def check_case(image,code,mask,enable,old):
    regs=[0]*32; regs[1]=0x9ad2; regs[10]=mask; regs[11]=enable
    regs[12]=0x12121212; regs[13]=0x13131313
    expected=(old|mask) if enable else (old & (~mask&MASK))
    for candidate in (None,code):
        pc,r,mem,events,steps=trace.run(image,0x19124,regs,{ADDRESS:old},candidate=candidate,stop=0x9ad2)
        require(pc==0x9ad2 and r[10]==expected and mem[ADDRESS]==expected,'result')
        require(r[11:14]==regs[11:14],'a1-a3 changed')
        require([(kind,addr,value) for _,kind,addr,value in events]==[('read',ADDRESS,old),('write',ADDRESS,expected)],'MMIO sequence')
        require(steps[0][2][0]=='beqz' and len(steps)<20,'branch order or execution bound')

def main():
    image=probe.BIN.read_bytes(); probe.check_identity(image)
    for name in probe.WINDOWS: probe.check_window(image,name)
    spec=json.loads((probe.ROOT/'experiments/tsl9-irq-initializer/spec-v1.json').read_bytes())
    clang=trace.TOOLS/'clang.exe'
    require(hashlib.sha256(clang.read_bytes()).hexdigest()==spec['tools']['clang.exe'],'compiler identity')
    source=(Path(__file__).parent/'branch_fence_candidate.c').read_bytes()
    ELF=runpy.run_path(str(probe.ROOT/spec['reader']))['ELF']
    # Exact additional encodings for this emitted candidate only.
    trace.OPS.update({'91c5':('beqz',11,12),'184f':('load',14,14,24),
                      '598d':('or',10,10,14),'39a0':('jump',14)})
    trace.WINDOW_RANGES.append((0x19142,0x19144))
    values=(0,1,0x40,0x80000000,0x55555555,0xffffffff)
    with tempfile.TemporaryDirectory() as d:
        src=Path(d)/'candidate.c'; src.write_bytes(source)
        for mode in ('c','cpp'):
            obj=Path(d)/(mode+'.o')
            flags=['-ffixed-x11','-ffixed-x12','-ffixed-x13']
            p=subprocess.run([str(clang),*spec['flags'][mode],*flags,'-c',str(src),'-o',str(obj)],capture_output=True,text=True)
            require(p.returncode==0,'compile '+mode+': '+p.stderr)
            e=ELF(obj); sec=e.section('.text.trial_19124'); code=e.data(sec)
            require(e.header[0]==1 and e.header[1]==243 and not e.program_headers and not e.relocations,'object')
            require([s for s in e.sections if s['flags']&2 and s['size']]==[sec] and code==CODE,'code')
            require(code!=image[0x19124-probe.BASE:0x19142-probe.BASE],'unexpected exact match')
            count=0
            for mask in values:
                for enable in (0,1,2,MASK):
                    for old in values:
                        check_case(image,code,mask,enable,old); count+=1
            mutated=bytearray(code); mutated[0]=0
            try: check_case(image,bytes(mutated),1,1,1)
            except ValueError as ex: require('unhandled instruction' in str(ex),'wrong mutation failure')
            else: raise ValueError('mutant accepted')
            print(mode,count,'synthetic cases pass; bad entry rejected; bytes',code.hex())
    print('PASS: both paths branch before synthetic MMIO; a1-a3 preserved on tested paths.')
    print('32 bytes != original 30; a4/a5, ABI, fault and actual device not established.')
if __name__=='__main__': main()
