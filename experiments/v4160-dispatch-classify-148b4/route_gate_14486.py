#!/usr/bin/env python3
"""Local decoder of dispatcher 0x14486..0x14498 command/length gate.

Initial a1, s0 and s2 are injected at this local entry, not necessarily original
function arguments. Synthetic byte read succeeds; no CPU traps, interference,
provider behavior or real reachability is modeled.
"""
START=0x14486
CODE=bytes.fromhex('9307000ce397f5c00547834704006318e934')
M=0xffffffff


def sign(v,n): return v-(1<<n) if v&(1<<(n-1)) else v


def run(code,a1,s0,s2,memory):
    r=[0]*32; r[11]=a1&M; r[8]=s0&M; r[18]=s2&M
    pc=START; reads=[]
    for _ in range(8):
        if pc in (0x14098,0x147e4,0x14498):
            return pc,{i:r[i] for i in (8,11,14,15,18)},reads
        off=pc-START
        if off<0 or off+2>len(code): raise ValueError('outside code')
        h=int.from_bytes(code[off:off+2],'little')
        if h&3!=3:
            if h!=0x4705: raise ValueError('unsupported compressed instruction')
            r[14]=1; pc+=2
        else:
            if off+4>len(code): raise ValueError('truncated instruction')
            w=int.from_bytes(code[off:off+4],'little')
            op=w&127; rd=(w>>7)&31; f=(w>>12)&7; rs1=(w>>15)&31
            if op==0x13 and f==0:
                r[rd]=(r[rs1]+sign(w>>20,12))&M; pc+=4
            elif op==3 and f==4:
                addr=(r[rs1]+sign(w>>20,12))&M
                r[rd]=memory[addr]; reads.append((addr,r[rd])); pc+=4
            elif op==0x63 and f==1:
                rs2=(w>>20)&31
                imm=(((w>>31)&1)<<12 | ((w>>7)&1)<<11 | ((w>>25)&63)<<5 | ((w>>8)&15)<<1)
                pc=(pc+sign(imm,13))&M if r[rs1]!=r[rs2] else pc+4
            else: raise ValueError('unsupported instruction')
        r[0]=0
    raise ValueError('instruction limit')
