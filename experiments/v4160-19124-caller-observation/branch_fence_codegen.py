#!/usr/bin/env python3
"""Compile a compiler-fenced C trial; static evidence only, not integration."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import probe
import trace

EXPECTED=bytes.fromhex('91c5b71502408c4d4d8d39a0b71502408c4d1345f5ff6d8db715024088cd8280')

def require(ok,msg):
    if not ok: raise ValueError(msg)

def check(code):
    require(code==EXPECTED,'candidate bytes')
    # C.BEQZ immediate for 0xc591: bits [8|4:3|7:6|2:1|5].
    h=int.from_bytes(code[:2],'little')
    immediate=(((h>>12)&1)<<8)|(((h>>10)&3)<<3)|(((h>>5)&3)<<6)|(((h>>3)&3)<<1)|(((h>>2)&1)<<5)
    if immediate&0x100: immediate-=0x200
    require((h&0xe003)==0xc001 and ((h>>7)&7)==3 and immediate==12,'branch decode')
    require(code[2:8]==bytes.fromhex('b71502408c4d') and code[12:18]==bytes.fromhex('b71502408c4d'),'MMIO prefixes')

def main():
    image=probe.BIN.read_bytes(); probe.check_identity(image)
    for name in probe.WINDOWS: probe.check_window(image,name)
    spec=json.loads((probe.ROOT/'experiments/tsl9-irq-initializer/spec-v1.json').read_bytes())
    clang=trace.TOOLS/'clang.exe'
    require(hashlib.sha256(clang.read_bytes()).hexdigest()==spec['tools']['clang.exe'],'compiler identity')
    source=(Path(__file__).parent/'branch_fence_candidate.c').read_bytes()
    ELF=runpy.run_path(str(probe.ROOT/spec['reader']))['ELF']
    with tempfile.TemporaryDirectory() as d:
        src=Path(d)/'candidate.c'; src.write_bytes(source)
        for mode in ('c','cpp'):
            obj=Path(d)/(mode+'.o')
            command=[str(clang),*spec['flags'][mode],'-ffixed-x12','-ffixed-x13','-c',str(src),'-o',str(obj)]
            p=subprocess.run(command,capture_output=True,text=True)
            require(p.returncode==0,'compile '+mode+': '+p.stderr)
            e=ELF(obj); sec=e.section('.text.trial_19124'); code=e.data(sec)
            require(e.header[0]==1 and e.header[1]==243 and not e.program_headers and not e.relocations,'object')
            require([s for s in e.sections if s['flags']&2 and s['size']]==[sec],'sections')
            check(code)
            for i in range(len(code)):
                mutant=bytearray(code); mutant[i]^=1
                try: check(bytes(mutant))
                except ValueError as ex: require(str(ex)=='candidate bytes','wrong mutation failure')
                else: raise ValueError('mutation accepted')
            print(mode,'bytes',code.hex(),'branch before both read paths; mutations',len(code))
            original=image[0x19124-probe.BASE:0x19142-probe.BASE]
            require(code!=original,'candidate unexpectedly equals BIN')
    print('PASS: compiler-fence trial; not stock profile or original bytes.')
    print('a1 is clobbered; signal-fence semantics, complete ABI and physical MMIO remain unverified.')
if __name__=='__main__': main()
