#!/usr/bin/env python3
"""Test local register hints for the zero branch, not inline machine code."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import probe
import trace
import branch_source_forms as baseline

HINTS={
    'address_a5': 'register volatile uint32_t *p __asm__("a5") = reg; uint32_t value = *p & ~mask;',
    'value_a4': 'register uint32_t v __asm__("a4") = *reg; uint32_t value = v & ~mask;',
    'both': 'register volatile uint32_t *p __asm__("a5") = reg; register uint32_t v __asm__("a4") = *p; uint32_t value = v & ~mask;',
}

def require(ok, message):
    if not ok: raise ValueError(message)

def main():
    image=probe.BIN.read_bytes(); probe.check_identity(image)
    for name in probe.WINDOWS: probe.check_window(image,name)
    spec=json.loads((probe.ROOT/'experiments/tsl9-irq-initializer/spec-v1.json').read_bytes())
    clang=trace.TOOLS/'clang.exe'
    require(hashlib.sha256(clang.read_bytes()).hexdigest()==spec['tools']['clang.exe'],'compiler identity')
    source=(Path(__file__).parent/'branch_dual_fence_candidate.c').read_text(encoding='utf-8')
    require(source.count(baseline.NEEDLE)==1,'source form anchor')
    original=image[0x19124-probe.BASE:0x19142-probe.BASE]
    require(baseline.EXPECTED[:14]==original[:14] and baseline.EXPECTED[14:]!=original[14:],'original comparison')
    ELF=runpy.run_path(str(probe.ROOT/spec['reader']))['ELF']
    with tempfile.TemporaryDirectory() as directory:
        src=Path(directory)/'candidate.c'
        for mode in ('c','cpp'):
            for label, form in HINTS.items():
                src.write_text(source.replace(baseline.NEEDLE,form),encoding='utf-8')
                obj=Path(directory)/(mode+'-'+label+'.o')
                result=subprocess.run([str(clang),*spec['flags'][mode],'-ffixed-x11','-ffixed-x12','-ffixed-x13','-c',str(src),'-o',str(obj)],capture_output=True,text=True)
                require(result.returncode==0,'compile '+mode+' '+label+': '+result.stderr)
                elf=ELF(obj); sec=elf.section('.text.trial_19124'); code=elf.data(sec)
                require(elf.header[0]==1 and elf.header[1]==243 and not elf.program_headers and not elf.relocations,'object')
                require([s for s in elf.sections if s['flags']&2 and s['size']]==[sec],'section inventory')
                baseline.check_bytes(code)
                bad=bytearray(code); bad[14]^=1
                try: baseline.check_bytes(bytes(bad))
                except ValueError as exc: require(str(exc)=='emitted bytes','mutation rejected for wrong reason')
                else: raise ValueError('mutation accepted')
                print(mode,label,'30 bytes, unchanged from unhinted candidate; differs from BIN')
    print('PASS: 6 compilations and 6 byte mutations; no other source forms excluded.')
    print('Compiler-specific local register hints, extra flags and fences; not formal integration.')

if __name__=='__main__': main()
