#!/usr/bin/env python3
"""Decode 0x147e4..0x14800 using injected direct-call effects.

Entry a5 is supplied from an earlier load, not reloaded here. Callbacks may
mutate shared synthetic memory and return the six tracked post-call registers.
Other entry/caller-saved registers are unknown, not modeled; callback effects
must be injected rather than inferred from their omitted register inputs. The
returned register mapping is a projection, not a complete machine state.
No provider body, fault, alignment, interrupt or reachability is modeled.
"""
START=0x147e4
END=0x14800
REJECT=0x1491a
CODE=bytes.fromhex('1307f00f6399e712034714006315f71289452685eff0efbaefb0fff0')
M=0xffffffff


def sign(value,bits):
    return value-(1<<bits) if value&(1<<(bits-1)) else value


def run(code,a5,s0,s1,s2,sp,memory,callback,*,a2=None):
    # Optional explicit a2 tracking extends, rather than changes, the legacy
    # six-register callback contract. The original code does not set a2 here.
    extended=a2 is not None
    r=[0]*32; r[15]=a5&M; r[8]=s0&M; r[9]=s1&M; r[18]=s2&M; r[2]=sp&M
    if extended: r[12]=a2&M
    mem=dict(memory); pc=START; reads=[]; calls=[]
    for _ in range(20):
        if pc in (END,REJECT):
            tracked=(2,8,9,10,11,12,18) if extended else (2,8,9,10,11,18)
            return pc,{i:r[i] for i in tracked},mem,reads,calls
        off=pc-START
        if off<0 or off+2>len(code): raise ValueError('outside code')
        h=int.from_bytes(code[off:off+2],'little')
        if h&3!=3:
            if h==0x4589: r[11]=2
            elif h==0x8526: r[10]=r[9]
            else: raise ValueError('unsupported compressed instruction')
            pc+=2
        else:
            if off+4>len(code): raise ValueError('truncated instruction')
            w=int.from_bytes(code[off:off+4],'little')
            op=w&127; rd=(w>>7)&31; f=(w>>12)&7; rs1=(w>>15)&31
            if op==0x13 and f==0:
                r[rd]=(r[rs1]+sign(w>>20,12))&M; pc+=4
            elif op==3 and f==4:
                addr=(r[rs1]+sign(w>>20,12))&M
                r[rd]=mem[addr]; reads.append((addr,r[rd])); pc+=4
            elif op==0x63 and f==1:
                rs2=(w>>20)&31
                imm=(((w>>31)&1)<<12 | ((w>>7)&1)<<11 | ((w>>25)&63)<<5 | ((w>>8)&15)<<1)
                pc=(pc+sign(imm,13))&M if r[rs1]!=r[rs2] else pc+4
            elif op==0x6f and rd==1:
                imm=(((w>>31)&1)<<20 | ((w>>12)&255)<<12 | ((w>>20)&1)<<11 | ((w>>21)&1023)<<1)
                target=(pc+sign(imm,21))&M; ret=(pc+4)&M
                call=(target,ret,r[10],r[11],r[8],r[9],r[18],r[2])
                if extended: call=(*call,r[12])
                calls.append(call)
                after=callback(call,mem)
                required={10,11,8,9,18,2,12} if extended else {10,11,8,9,18,2}
                if not isinstance(after,dict) or set(after)!=required: raise ValueError('callback register set')
                for reg,val in after.items(): r[reg]=val&M
                r[1]=ret; pc=ret
            else: raise ValueError('unsupported instruction')
        r[0]=0
    raise ValueError('instruction limit')
