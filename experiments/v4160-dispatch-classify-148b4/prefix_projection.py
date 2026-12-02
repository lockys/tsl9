#!/usr/bin/env python3
"""Decode 0x1486a..0x1488e with an explicit injected call return state.

The indirect provider is not executed. Only its s2 return value is injected;
the continuation reinitializes the modeled argument/counter registers.
No claim is made about other registers, stack effects, traps or reachability.
"""
MASK=0xffffffff
START=0x1486a
STOP=0x1488e
CODE=bytes.fromhex('791931464810814542098297135909011359190001468147014781461305f07f05688968')


def run(code, length, sp, provider, return_s2, stop_at_call=False):
    r=[0]*32
    r[18]=length&MASK; r[2]=sp&MASK; r[15]=provider&MASK
    pc=START; call=None
    for _ in range(20):
        if pc==STOP:
            if call is None: raise ValueError('missing provider call')
            return call,tuple(r[n] for n in (18,12,13,14,15,10,16,17)),pc
        off=pc-START
        if off<0 or off+2>len(code): raise ValueError('PC outside prefix')
        h=int.from_bytes(code[off:off+2],'little')
        if h&3!=3:
            pc+=2
            if h==0x1979: r[18]=(r[18]-2)&MASK
            elif h==0x4631: r[12]=12
            elif h==0x1048: r[10]=(r[2]+36)&MASK
            elif h==0x4581: r[11]=0
            elif h==0x0942: r[18]=(r[18]<<16)&MASK
            elif h==0x9782:
                if call is not None: raise ValueError('duplicate call')
                call=(r[15]&~1,pc,r[10],r[11],r[12],r[18])
                if stop_at_call: return call,None,pc
                r[18]=return_s2&MASK
            elif h==0x4601: r[12]=0
            elif h==0x4781: r[15]=0
            elif h==0x4701: r[14]=0
            elif h==0x4681: r[13]=0
            elif h==0x6805: r[16]=0x1000
            elif h==0x6889: r[17]=0x2000
            else: raise ValueError('unsupported compressed instruction')
        else:
            if off+4>len(code): raise ValueError('truncated instruction')
            w=int.from_bytes(code[off:off+4],'little'); pc+=4
            op,rd,f,rs1=(w&127),(w>>7)&31,(w>>12)&7,(w>>15)&31
            if op==0x13 and f==5 and w>>25==0:
                r[rd]=r[rs1]>>((w>>20)&31)
            elif op==0x13 and f==0:
                imm=w>>20; imm=imm-4096 if imm&2048 else imm
                r[rd]=(r[rs1]+imm)&MASK
            else: raise ValueError('unsupported instruction')
        r[0]=0
    raise ValueError('instruction limit')
