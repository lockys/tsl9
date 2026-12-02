#!/usr/bin/env python3
"""Dual compiler-fence candidate: bounded successful-access comparison only.

Additional reserved registers and compiler fences are not the formal profile.
The model is not a CPU, trap, interrupt, ABI, or physical device proof.
"""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import probe
import trace

CODE=bytes.fromhex('99c5371702401c4f5d8d08cf8280371702401c4f1345f5ff7d8d08cf8280')
ADDRESS=0x40021018
MASK=0xffffffff

def require(ok,msg):
    if not ok: raise ValueError(msg)

def check_case(image,code,mask,enable,old):
    regs=[0]*32; regs[1]=0x9ad2; regs[10]=mask; regs[11]=enable
    regs[12]=0x12121212; regs[13]=0x13131313
    expected=(old|mask) if enable else old & (~mask&MASK)
    results=[trace.run(image,0x19124,regs,{ADDRESS:old},candidate=x,stop=0x9ad2) for x in (None,code)]
    for pc,r,mem,events,steps in results:
        require(pc==0x9ad2 and r[10]==expected and mem[ADDRESS]==expected,'result')
        require(r[11:14]==regs[11:14],'a1-a3')
        expected_events=[(0x1912a if enable else 0x19136,'read',ADDRESS,old),
                         (0x1912e if enable else 0x1913e,'write',ADDRESS,expected)]
        require(events==expected_events,'MMIO sequence')
        require(steps[0][2][0]=='beqz' and len(steps)<20,'branch order')
    if enable:
        require(results[0][1]==results[1][1] and results[0][4]==results[1][4],'enabled trace')
    else:
        require(results[0][1][14:16]==[old,0x40021000] and results[1][1][14:16]==[0x40021000,old],'disabled register difference')

def main():
    image=probe.BIN.read_bytes(); probe.check_identity(image)
    for name in probe.WINDOWS: probe.check_window(image,name)
    spec=json.loads((probe.ROOT/'experiments/tsl9-irq-initializer/spec-v1.json').read_bytes())
    clang=trace.TOOLS/'clang.exe'
    require(hashlib.sha256(clang.read_bytes()).hexdigest()==spec['tools']['clang.exe'],'compiler identity')
    source=(Path(__file__).parent/'branch_dual_fence_candidate.c').read_bytes()
    ELF=runpy.run_path(str(probe.ROOT/spec['reader']))['ELF']
    trace.OPS['7d8d']=('and',10,10,15)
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
            original=image[0x19124-probe.BASE:0x19142-probe.BASE]
            require(code[:14]==original[:14] and code[14:]!=original[14:],'binary comparison')
            count=0
            for mask in values:
                for enable in (0,1,2,MASK):
                    for old in values:
                        check_case(image,code,mask,enable,old); count+=1
            mutant=bytearray(code); mutant[0]=0
            try: check_case(image,bytes(mutant),1,1,1)
            except ValueError as ex: require('unhandled instruction' in str(ex),'wrong mutant failure')
            else: raise ValueError('mutant accepted')
            print(mode,count,'cases PASS; enabled path bytes identical; disabled a4/a5 reversed')
    print('PASS: 30-byte candidate, same synthetic MMIO and enabled trace, not same binary.')
    print('Extra flags and signal fences change compilation conditions; no device/ABI claim.')
if __name__=='__main__': main()
