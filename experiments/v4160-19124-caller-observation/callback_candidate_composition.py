#!/usr/bin/env python3
"""Compose original callback callsite with real-compiled dual-fence candidate.

Synthetic RAM/MMIO, bounded selected path, no interrupt or device execution.
"""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import probe
import trace
import callback_callsite_1986e as caller
import branch_dual_fence as candidate

ADDRESS=0x40021018

def require(ok,msg):
    if not ok: raise ValueError(msg)

def compare(image,code,sp):
    regs=[0]*32; regs[2]=sp; regs[9]=0x20000040; regs[15]=0x11223144
    memory={(regs[9]+off)&0xffffffff:0xaabb0000+off for off in (28,32,36,40,56)}
    memory[ADDRESS]=0x135798df
    before,mem,call_events=caller.project(image,regs,memory)
    require(before[1]==0x19872 and before[10]==512 and before[11]==1,'caller boundary')
    reference=trace.run(image,0x19124,before,mem,stop=0x19872)
    trial=trace.run(image,0x19124,before,mem,candidate=code,stop=0x19872)
    require(reference==trial,'caller/callee outcome mismatch')
    pc,r,after,events,steps=reference
    expected=mem[ADDRESS]|512
    require(pc==0x19872 and r[10]==expected and after[ADDRESS]==expected,'return value')
    require(events==[(0x1912a,'read',ADDRESS,mem[ADDRESS]),(0x1912e,'write',ADDRESS,expected)],'helper events')
    require(len(call_events)==11 and steps[0][2][0]=='beqz','path')
    return mem[ADDRESS],expected

def main():
    image=probe.BIN.read_bytes(); probe.check_identity(image)
    for name in probe.WINDOWS: probe.check_window(image,name)
    spec=json.loads((probe.ROOT/'experiments/tsl9-irq-initializer/spec-v1.json').read_bytes())
    clang=trace.TOOLS/'clang.exe'
    require(hashlib.sha256(clang.read_bytes()).hexdigest()==spec['tools']['clang.exe'],'compiler identity')
    source=(Path(__file__).parent/'branch_dual_fence_candidate.c').read_bytes()
    ELF=runpy.run_path(str(probe.ROOT/spec['reader']))['ELF']
    with tempfile.TemporaryDirectory() as d:
        src=Path(d)/'candidate.c'; src.write_bytes(source)
        for mode in ('c','cpp'):
            obj=Path(d)/(mode+'.o')
            p=subprocess.run([str(clang),*spec['flags'][mode],'-ffixed-x11','-ffixed-x12','-ffixed-x13','-c',str(src),'-o',str(obj)],capture_output=True,text=True)
            require(p.returncode==0,'compile '+mode+': '+p.stderr)
            e=ELF(obj); sec=e.section('.text.trial_19124'); code=e.data(sec)
            require(e.header[0]==1 and e.header[1]==243 and not e.program_headers and not e.relocations,'object')
            require([s for s in e.sections if s['flags']&2 and s['size']]==[sec] and code==candidate.CODE,'candidate code')
            for sp in (0x20001000,0x20000058,0x40021014):
                old,new=compare(image,code,sp)
                print(mode,'sp=%#x'%sp,'helper read=%#x result=%#x'%(old,new))
            # A decodable semantic change: OR a0,a5 -> AND a0,a5.
            trace.OPS['7d8d']=('and',10,10,15)
            mutant=bytearray(code); mutant[8:10]=bytes.fromhex('7d8d')
            try: compare(image,bytes(mutant),0x20001000)
            except ValueError as ex: require(str(ex)=='caller/callee outcome mismatch','wrong mutant failure')
            else: raise ValueError('semantic mutant accepted')
    print('PASS: actual compiled candidates and synthetically composed callback path; semantic mutant rejected.')
    print('Same interpreter and injected memory: no physical alias, callback reachability, ABI or interrupt proof.')
if __name__=='__main__': main()
