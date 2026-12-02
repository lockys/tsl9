#!/usr/bin/env python3
"""Reproducible source-form experiment; no original firmware changes."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import probe
import trace

NEEDLE='uint32_t value = *reg & ~mask;'
EXPECTED=bytes.fromhex('99c5371702401c4f5d8d08cf8280371702401c4f1345f5ff7d8d08cf8280')
FORMS={
 'mask_first':'mask = ~mask; uint32_t value = *reg & mask;',
 'read_then_not':'uint32_t value = *reg; mask = ~mask; value &= mask;',
 'separate':'uint32_t value = *reg; uint32_t inv = ~mask; value = inv & value;',
 'read_and_not':'uint32_t value = *reg; value &= ~mask;',
 'not_first':'uint32_t inv = ~mask; uint32_t value = *reg & inv;',
 'two_pointer':'volatile uint32_t *reg2 = (volatile uint32_t *)(uintptr_t)0x40021018u; uint32_t value = *reg2 & ~mask;',
 'xor':'uint32_t value = *reg & (mask ^ UINT32_MAX);',
}
VOLATILE='volatile uint32_t inv = ~mask; uint32_t value = *reg & inv;'

def require(ok,msg):
    if not ok: raise ValueError(msg)

def check_bytes(code):
    require(code==EXPECTED,'emitted bytes')

def main():
    image=probe.BIN.read_bytes(); probe.check_identity(image)
    for name in probe.WINDOWS: probe.check_window(image,name)
    spec=json.loads((probe.ROOT/'experiments/tsl9-irq-initializer/spec-v1.json').read_bytes())
    clang=trace.TOOLS/'clang.exe'
    require(hashlib.sha256(clang.read_bytes()).hexdigest()==spec['tools']['clang.exe'],'compiler identity')
    source=(Path(__file__).parent/'branch_dual_fence_candidate.c').read_text(encoding='utf-8')
    require(source.count(NEEDLE)==1,'source form anchor')
    ELF=runpy.run_path(str(probe.ROOT/spec['reader']))['ELF']
    flags=['-ffixed-x11','-ffixed-x12','-ffixed-x13']
    original=image[0x19124-probe.BASE:0x19142-probe.BASE]
    require(EXPECTED[:14]==original[:14] and EXPECTED[14:]!=original[14:],'BIN comparison')
    with tempfile.TemporaryDirectory() as d:
        src=Path(d)/'candidate.c'
        for mode in ('c','cpp'):
            for label,form in list(FORMS.items())+[('volatile_local',VOLATILE)]:
                src.write_text(source.replace(NEEDLE,form),encoding='utf-8')
                obj=Path(d)/(mode+'-'+label+'.o')
                p=subprocess.run([str(clang),*spec['flags'][mode],*flags,'-c',str(src),'-o',str(obj)],capture_output=True,text=True)
                if label=='volatile_local':
                    require(p.returncode!=0 and 'Stack pointer required, but has been reserved' in p.stderr,'volatile local diagnostic')
                    print(mode,label,'expected reserved-stack failure'); continue
                require(p.returncode==0,'compile '+mode+' '+label+': '+p.stderr)
                e=ELF(obj); sec=e.section('.text.trial_19124'); code=e.data(sec)
                require(e.header[0]==1 and e.header[1]==243 and not e.program_headers and not e.relocations,'object')
                require([s for s in e.sections if s['flags']&2 and s['size']]==[sec],'sections')
                check_bytes(code)
                mutant=bytearray(code); mutant[14]^=1
                try: check_bytes(bytes(mutant))
                except ValueError as ex: require(str(ex)=='emitted bytes','wrong mutation failure')
                else: raise ValueError('mutant accepted')
                print(mode,label,'same candidate bytes; mutated copy rejected')
    print('PASS: seven source forms in each language; volatile local requires reserved stack.')
    print('Limited trials only; extra compiler flags and fences; no equivalence or impossibility claim.')
if __name__=='__main__': main()
