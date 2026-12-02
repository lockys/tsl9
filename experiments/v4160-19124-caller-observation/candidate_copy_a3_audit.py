#!/usr/bin/env python3
"""Bounded synthetic a3 comparison for a conditional reference copy provider."""
import importlib.util
from pathlib import Path
import runpy
import probe

ROOT=probe.ROOT

def load(path,name):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

def require(ok,msg):
    if not ok: raise ValueError(msg)

def run(m,seed,dst,src,count,fault=None):
    data=bytes((i*37+11)&255 for i in range(384))
    machine=m.Machine(data,dst,src,count,unmapped_writes=(() if fault is None else (fault,)))
    machine.r[13]=seed
    try: machine.run(budget=2000); status='return'
    except m.Halt as exc: status='halt:'+str(exc)
    return status,bytes(machine.data),machine.mmio,tuple(machine.effects),machine.r[13]

def main():
    image=probe.BIN.read_bytes(); probe.check_identity(image)
    require(probe.jal(image,0x9264)==(1,0x131c2,0x9268),'caller edge')
    prefix=bytes.fromhex('b7070400fc474111b78507081306000706c6938505a01795ff1f1305450c8297')
    require(image[0x131c2-probe.BASE:0x131c2-probe.BASE+len(prefix)]==prefix,'APP prefix')
    refs=runpy.run_path(str(ROOT/'experiments/v4160-source-coverage-assessment/filter_reference_providers.py'))
    name,path,digest,copy,fill=refs['CANDIDATES'][0]
    raw=(ROOT/path).read_bytes(); refs['check'](raw,digest,copy,fill)
    m=load('experiments/tsl9-copy-instruction-interpreter/interpreter.py','copy_interpreter')
    require(m.BODY==refs['COPY'] and m.BASE==0x20000332,'mapped body')
    require(int.from_bytes(raw[0x4c:0x50],'little')==m.BASE,'reference slot')
    data=bytes((i*37+11)&255 for i in range(384)); R=m.RAM
    cases=((R+192,R,112,None),(R+2,R,112,None),(R,R+2,112,None),
           (R,R,112,None),(0,R,112,None),(R,0,112,None),
           (R+192,R,112,R+199))
    seeds=(0,0x13131313,0x13579bdf,0xffffffff)
    for dst,src,count,fault in cases:
        results=[run(m,seed,dst,src,count,fault) for seed in seeds]
        require(all(r[:4]==results[0][:4] for r in results),'incoming a3 changes modeled effects')
        if fault is None and dst==R+192 and src==R:
            require(results[0][0]=='return','non-overlap did not return')
            expected=bytearray(data); expected[192:304]=data[:112]
            require(results[0][1]==bytes(expected),'non-overlap copy mismatch')
        if fault is not None:
            require(results[0][0]=='halt:unmapped data','fault not exercised')
        print('case',hex(dst),hex(src),'fault',fault,'status',results[0][0],
              'a3-after',','.join(hex(r[4]) for r in results))
    print('PASS: %d synthetic runs; APP prefix checked as bytes, not executed.'%(len(cases)*len(seeds)))
    print('Null guards retain incoming a3; normal nonempty cases overwrite it.')
    print('Candidate reference only: mapping, installed ROM, real addresses and ABI unproved.')
if __name__=='__main__': main()
