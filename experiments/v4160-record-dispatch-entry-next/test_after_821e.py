#!/usr/bin/env python3
"""Pinned opcode whitelist and hand-mapped instruction interpreter, not a general decoder."""
import sys
sys.dont_write_bytecode = True
import ctypes as C
import hashlib
import random
import subprocess
import tempfile
from pathlib import Path
import test as entry

HERE=Path(__file__).resolve().parent
M=0xffffffff
need=entry.require
# Encoding whitelist is intentionally finite, not a general RISC-V decoder.
SPEC=[('05cd','beqz',10,0x12a5e),('8347b400','load',15,8,11,1),('8def','bnez',15,0x12a66),('83570400','load',15,8,0,2),('03462400','load',12,8,2,1),('231a0100','store',0,2,20,2),('3ec6','store',15,2,12,4),('230bc100','store',12,2,22,1),('b7070400','imm',15,0x40000),('fc47','load',15,15,76,4),('93053400','addi',11,8,3),('13057101','addi',10,2,23),('8297','jalr',15,0x12a50),('b250','load',1,2,44,4),('2254','load',8,2,40,4),('4561','addi',2,2,48),('8280','ret',1),('2285','mv',10,8),('ef404011','jal',0x16b7c,0x12a6c)]
# The bytes 12a50..12a5d are after the indirect call and outside scope.
RANGES=[(0x12a26,0x12a50),(0x12a5e,0x12a6c)]

def decode(image):
    table={}; k=0
    for start,end in RANGES:
        pc=start
        while pc<end:
            need(k<len(SPEC),'unexpected instruction'); item=SPEC[k]; expected=bytes.fromhex(item[0]); off=pc-0x8000
            raw=image[off:off+len(expected)]
            need(len(raw)==len(expected),'truncated instruction')
            need(raw==expected,f'unsupported or modified opcode at {pc:x}')
            table[pc]=(len(raw),item[1:]); pc+=len(raw); k+=1
        need(pc==end,'instruction overrun')
    need(k==len(SPEC),'missing instructions')
    return table

class State(C.Structure):
    _fields_=[(n,C.c_uint32) for n in ('sp','s0','ra','a0','a1','a2','a5','pc')]
MEM=C.CFUNCTYPE(C.c_uint32,C.c_void_p,C.c_uint32,C.c_uint32,C.c_uint32,C.c_uint32)

def access(mem,events,addr,size,write,value=0):
    addr &= M
    if write:
        value &= (1 << (8*size))-1
        for j in range(size): mem[(addr+j)&M]=(value>>(j*8))&255
    else: value=sum(mem.get((addr+j)&M,0)<<(j*8) for j in range(size))
    events.append((addr,size,write,value)); return value

def oracle(table,before,mem):
    r=[0]*32
    for reg,v in zip((2,8,1,10,11,12,15),before[:7]): r[reg]=v
    pc=before[7]; events=[]
    for _ in range(30):
        need(pc in table,'unknown control flow'); size,ins=table[pc]; op=ins[0]; nxt=pc+size
        if op=='beqz': nxt=ins[2] if not r[ins[1]] else nxt
        elif op=='bnez': nxt=ins[2] if r[ins[1]] else nxt
        elif op=='load': r[ins[1]]=access(mem,events,r[ins[2]]+ins[3],ins[4],0)
        elif op=='store': access(mem,events,r[ins[2]]+ins[3],ins[4],1,r[ins[1]])
        elif op=='addi': r[ins[1]]=(r[ins[2]]+ins[3])&M
        elif op=='imm': r[ins[1]]=ins[2]
        elif op=='mv': r[ins[1]]=r[ins[2]]
        elif op=='jalr': nxt=r[ins[1]]&~1; r[1]=ins[2]; pc=nxt; break
        elif op=='jal': r[1]=ins[2]; pc=ins[1]; break
        elif op=='ret': pc=r[ins[1]]&~1; break
        else: raise ValueError('unexpected operation')
        pc=nxt
    else: raise ValueError('instruction limit')
    return tuple(r[i] for i in (2,8,1,10,11,12,15))+(pc,),events

def build(tmp,cpp):
    vc=r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
    dll=Path(tmp)/('after_cpp.dll' if cpp else 'after_c.dll'); batch=Path(tmp)/('after_cpp.cmd' if cpp else 'after_c.cmd')
    flags='/TP /std:c++17' if cpp else '/TC /std:c11'
    batch.write_text(f'@echo off\ncall "{vc}" >nul && cl /nologo /W4 /WX /LD {flags} "{HERE / "after_821e.c"}" /link /OUT:"{dll}"\n')
    subprocess.run(['cmd.exe','/d','/c',str(batch)],cwd=tmp,check=True)
    lib=C.CDLL(str(dll)); lib.after_821e.argtypes=[C.POINTER(State),MEM,C.c_void_p]; lib.after_821e.restype=None
    return lib

def run():
    image=entry.BIN.read_bytes()
    need(len(image)==76800 and hashlib.sha256(image).hexdigest()==entry.PIN,'BIN pin')
    table=decode(image)
    for pc,(size,_) in table.items():
        altered=bytearray(image); altered[pc-0x8000]^=4
        try: decode(altered)
        except ValueError: pass
        else: raise ValueError('mutation accepted')
    try: decode(image[:0xaa6b])
    except ValueError: pass
    else: raise ValueError('truncation accepted')
    rng=random.Random(0x12a26); seen=set()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        libs=[build(tmp,cpp) for cpp in (False,True)]
        for case in range(3000):
            sp=([0,0xfffffff0,0xffffffff,0x40040,0x20000100][case%5] if case<1000 else rng.getrandbits(32))
            s0=([sp+12,sp+19,0x40041,0xffffffff,rng.getrandbits(32)][case%5])&M
            a0=0 if case%3==0 else rng.getrandbits(32)|1
            before=(sp,s0,rng.getrandbits(32),a0,rng.getrandbits(32),rng.getrandbits(32),rng.getrandbits(32),0x12a26)
            seed={}
            def put(addr,value,size):
                for j in range(size): seed[(addr+j)&M]=(value>>(8*j))&255
            put((sp+44)&M,rng.getrandbits(32),4); put((sp+40)&M,rng.getrandbits(32),4)
            put(s0,rng.getrandbits(32),4); put((s0+11)&M,0 if case%2 else 5,1); put(0x4004c,rng.getrandbits(32),4)
            expectedmem=seed.copy(); expected,events=oracle(table,before,expectedmem)
            seen.add('return' if not a0 else ('direct' if len(events)==1 else 'indirect'))
            for lib in libs:
                mem=seed.copy(); actual=[]
                @MEM
                def callback(_ctx,addr,size,write,value): return access(mem,actual,addr,size,write,value)
                s=State(*before); lib.after_821e(C.byref(s),callback,None)
                got=tuple(getattr(s,n) for n,_ in State._fields_)
                need((got,actual,mem)==(expected,events,expectedmem),f'differential case {case}')
        need(seen=={'return','direct','indirect'},f'coverage {seen}')
        # A modified interpreter stack-load address must differ from the pinned mapping.
        base=(0x1000,0x2000,7,0,0,0,0,0x12a26); mem={0x102c:1,0x1028:2}
        good,ev=oracle(table,base,mem.copy()); need(ev[0][0]!=ev[1][0] and good[-1]==0,'return negative fixture')
        changed=dict(table); changed[0x12a60]=(2,('load',8,2,44,4))
        need(oracle(changed,base,mem.copy())!=(good,ev),'semantic negative undetected')
        # Compare real C against deliberately wrong JALR target and link mappings.
        base=(0x1000,0x2000,7,1,0,0,0,0x12a26)
        seed={0x200b:0,0x4004c:0x35,0x4004d:0x12,0x4004e:0,0x4004f:0}
        correct_mem=seed.copy(); correct,events=oracle(table,base,correct_mem)
        for lib in libs:
            actual_mem=seed.copy(); actual=[]
            @MEM
            def cb(_ctx,addr,size,write,value): return access(actual_mem,actual,addr,size,write,value)
            state=State(*base); lib.after_821e(C.byref(state),cb,None)
            actual_result=(tuple(getattr(state,n) for n,_ in State._fields_),actual,actual_mem)
            need(actual_result==(correct,events,correct_mem),'indirect witness mismatch')
            for wrong in (('jalr',15,0x12a52),('jalr',8,0x12a50)):
                altered=dict(table); altered[0x12a4e]=(2,wrong)
                wrong_mem=seed.copy(); result,wrong_events=oracle(altered,base,wrong_mem)
                need(actual_result!=(result,wrong_events,wrong_mem),'indirect semantic mutation undetected')
        kernel=C.WinDLL('kernel32',use_last_error=True); kernel.FreeLibrary.argtypes=[C.c_void_p]; kernel.FreeLibrary.restype=C.c_int
        for lib in libs: need(kernel.FreeLibrary(lib._handle)!=0,'FreeLibrary')
    print('PASS: fixed BIN, finite decoding, mutations, semantic negative, 3000 C11/C++17 differential cases')

if __name__=='__main__': run()
