#!/usr/bin/env python3
"""0x14848..0x1488e projected with three explicit injected provider returns.

Word reads use synthetic byte memory; provider callbacks own any changes to
that memory and return the next s2/s3. Normal returns and stable sp are assumed.
This does not execute provider code, test traps, or establish reachability.
"""
import importlib.util
from pathlib import Path

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('prefix_three_call',HERE/'prefix_projection.py')
prefix=importlib.util.module_from_spec(spec); spec.loader.exec_module(prefix)
M=0xffffffff
START=0x14848
END=0x1486a
CODE=bytes.fromhex('b709040083a789041306000781450818829783a78904314681452808829783a78904')


def get32(mem,addr):
    return sum(mem[(addr+i)&M]<<(8*i) for i in range(4))


def put32(mem,addr,value):
    for i in range(4): mem[(addr+i)&M]=(value>>(8*i))&255


def run(code, tail, s2, sp, memory, provider):
    r=[0]*32; r[18]=s2&M; r[2]=sp&M
    mem=dict(memory); pc=START; calls=[]; reads=[]
    for _ in range(30):
        if pc==END:
            call,_,_=prefix.run(tail,r[18],r[2],r[15],0,stop_at_call=True)
            # Third provider sees the value after decrement and left shift.
            ret_s2,ret_s3=provider(call[0],call[1],call[2:5],call[5],r[19],mem)
            call2,regs,end=prefix.run(tail,r[18],r[2],r[15],ret_s2)
            if call2!=call: raise ValueError('inconsistent third call')
            calls.append(call)
            return reads,calls,regs,end,mem,ret_s3&M
        off=pc-START
        if off<0 or off+2>len(code): raise ValueError('PC outside first window')
        h=int.from_bytes(code[off:off+2],'little')
        if h&3!=3:
            pc+=2
            if h==0x4581: r[11]=0
            elif h==0x4631: r[12]=12
            elif h==0x1808: r[10]=(r[2]+48)&M
            elif h==0x0828: r[10]=(r[2]+24)&M
            elif h==0x9782:
                call=(r[15]&~1,pc,r[10],r[11],r[12],r[18]); calls.append(call)
                r[18],r[19]=provider(call[0],call[1],call[2:5],call[5],r[19],mem)
                r[18]&=M; r[19]&=M
            else: raise ValueError('unsupported compressed instruction')
        else:
            if off+4>len(code): raise ValueError('truncated instruction')
            w=int.from_bytes(code[off:off+4],'little'); pc+=4
            op,rd,f,rs1=(w&127),(w>>7)&31,(w>>12)&7,(w>>15)&31
            if op==0x37: r[rd]=w&0xfffff000
            elif op==0x13 and f==0:
                imm=w>>20; imm=imm-4096 if imm&2048 else imm
                r[rd]=(r[rs1]+imm)&M
            elif op==3 and f==2:
                imm=w>>20; imm=imm-4096 if imm&2048 else imm
                addr=(r[rs1]+imm)&M; r[rd]=get32(mem,addr); reads.append((addr,r[rd]))
            else: raise ValueError('unsupported instruction')
        r[0]=0
    raise ValueError('instruction limit')
