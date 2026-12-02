#!/usr/bin/env python3
"""Offline register-reservation trial, not the project's original build profile."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import probe

EXPECTED=bytes.fromhex('371702401c4f99c15d8d21a01345f5ff7d8d08cf8280')

def require(ok,msg):
    if not ok: raise ValueError(msg)

def check(code):
    require(code==EXPECTED,'unexpected emitted code')

def main():
    spec=json.loads((probe.ROOT/'experiments/tsl9-irq-initializer/spec-v1.json').read_bytes())
    firmware=(probe.ROOT/spec['firmware']).read_bytes(); probe.check_bin(firmware)
    reader=runpy.run_path(str(probe.ROOT/spec['reader']))['ELF']
    clang=probe.TOOLS/'clang.exe'
    require(hashlib.sha256(clang.read_bytes()).hexdigest()==spec['tools']['clang.exe'],'compiler identity')
    source=(probe.HERE/'candidate.c').read_bytes()
    require(hashlib.sha256(source).hexdigest()=='bbdbd82acd2c6c9c4b39c500934b0c893826d07ce2f793eb391b06a8b081b5c4','candidate identity')
    original=firmware[0x19124-0x8000:0x19142-0x8000]
    with tempfile.TemporaryDirectory() as temp:
        src=Path(temp)/'candidate.c'; src.write_bytes(source)
        for mode in ('c','cpp'):
            obj=Path(temp)/(mode+'.o')
            cmd=[str(clang),*spec['flags'][mode],'-ffixed-x12','-ffixed-x13','-c',str(src),'-o',str(obj)]
            result=subprocess.run(cmd,capture_output=True,text=True)
            require(result.returncode==0,'compile '+mode+': '+result.stderr)
            e=reader(obj); section=e.section('.text.trial_19124'); code=e.data(section)
            require(e.header[0]==1 and e.header[1]==243 and not e.program_headers,'object type')
            require([s for s in e.sections if s['flags']&2 and s['size']]==[section] and not e.relocations,'allocated sections / relocations')
            check(code)
            mutant=bytearray(code); mutant[0]^=1
            try: check(bytes(mutant))
            except ValueError as exc: require(str(exc)=='unexpected emitted code','wrong mutant rejection')
            else: raise ValueError('mutant accepted')
            print(mode,'fixed a2/a3 candidate',code.hex(),'original',original.hex(), 'match',code==original)
            require(code!=original,'unexpected exact match')
    print('PASS: original source compiled with extra reserved registers; not the formal profile.')
    print('Static emitted bytes only; no actual ABI, fault or device proof.')
if __name__=='__main__': main()
