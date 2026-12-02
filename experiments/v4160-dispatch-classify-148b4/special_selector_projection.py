#!/usr/bin/env python3
"""Finite decoder at 0x14812..0x14848, entering one of three selector cases.

Only a0/a1/a2 are tracked. Direct-call effects are supplied by the caller;
no provider code, faults, interrupts, other registers, or reachability are
modeled. Inputs are local post-selector state, not function entry state.
"""
START=0x14812
END=0x14848
CODE=bytes.fromhex('0145efe0afa50545efe06fa80945efe00fa805469305c00b6ff01f8f0545efe0efa30145d5b70945efe04fa30145efe00fa60545e9bf')
M=0xffffffff

def signed(x,bits): return x-(1<<bits) if x & (1<<(bits-1)) else x

def run(code,value,a0,a1,a2,callback):
    pc={0:0x14812,0x1000:0x1482e,0x2000:0x14838}.get(value)
    if pc is None: return 0x14848,(a0&M,a1&M,a2&M),[]
    r={10:a0&M,11:a1&M,12:a2&M}; calls=[]
    for _ in range(20):
        if pc==0x1411a: return pc,(r[10],r[11],r[12]),calls
        off=pc-START
        if off<0 or off+2>len(code): raise ValueError('outside special case')
        h=int.from_bytes(code[off:off+2],'little')
        if h&3!=3:
            if h&3==1 and h>>13==2:
                rd=(h>>7)&31; imm=signed(((h>>12)&1)<<5|((h>>2)&31),6)
                if rd not in r: raise ValueError('unsupported c.li register')
                r[rd]=imm&M; pc+=2
            elif h&3==1 and h>>13==5:
                imm=(((h>>12)&1)<<11 | ((h>>11)&1)<<4 | ((h>>9)&3)<<8 |
                     ((h>>8)&1)<<10 | ((h>>7)&1)<<6 | ((h>>6)&1)<<7 |
                     ((h>>3)&7)<<1 | ((h>>2)&1)<<5)
                pc=(pc+signed(imm,12))&M
            else: raise ValueError('unsupported compressed instruction')
        else:
            if off+4>len(code): raise ValueError('truncated instruction')
            w=int.from_bytes(code[off:off+4],'little'); op=w&127; rd=(w>>7)&31
            if op==0x6f and rd in (0,1):
                imm=(((w>>31)&1)<<20 | ((w>>21)&1023)<<1 | ((w>>20)&1)<<11 | ((w>>12)&255)<<12)
                target=(pc+signed(imm,21))&M; ret=(pc+4)&M
                if rd==1:
                    calls.append((target,ret,r[10],r[11],r[12]))
                    result=callback(target,ret,r[10],r[11],r[12])
                    if len(result)!=3: raise ValueError('callback result')
                    for reg,v in zip((10,11,12),result): r[reg]=v&M
                    pc=ret
                else: pc=target
            elif op==0x13 and ((w>>12)&7)==0 and ((w>>15)&31)==0 and rd in r:
                r[rd]=signed(w>>20,12)&M; pc+=4
            else: raise ValueError('unsupported instruction')
    raise ValueError('instruction limit')
