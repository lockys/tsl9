#!/usr/bin/env python3
"""Finite RV32/RVC decoder for the original 0x14800 value dispatch.

The lhu reads ordinary synthetic byte memory. Successful accesses and no
interference are assumed; the returned branch target is not reachability proof.
"""
START=0x14800
END=0x14812
CODE=bytes.fromhex('8357240005676384e70209676386e70285ef')
M=0xffffffff


def signed(value,bits):
    return value-(1<<bits) if value&(1<<(bits-1)) else value


def run(code,s0,mem):
    regs=[0]*32; regs[8]=s0&M; pc=START; reads=[]
    for _ in range(8):
        if pc in (0x14812,0x1482e,0x14838,0x14848):
            return pc,regs[15],reads
        off=pc-START
        if off<0 or off+2>len(code): raise ValueError('outside code')
        h=int.from_bytes(code[off:off+2],'little')
        if h&3!=3:
            if h&3==1 and (h>>13)==3:
                rd=(h>>7)&31
                if rd in (0,2): raise ValueError('unsupported c.lui')
                imm=signed(((h>>12)&1)<<5 | ((h>>2)&31),6)
                regs[rd]=(imm<<12)&M; pc+=2
            elif h&3==1 and (h>>13)==7:
                rs=8+((h>>7)&7)
                imm=(((h>>12)&1)<<8 | ((h>>10)&3)<<3 | ((h>>5)&3)<<6 |
                     ((h>>3)&3)<<1 | ((h>>2)&1)<<5)
                pc=(pc+signed(imm,9))&M if regs[rs]!=0 else pc+2
            else: raise ValueError('unsupported compressed instruction')
        else:
            if off+4>len(code): raise ValueError('truncated instruction')
            w=int.from_bytes(code[off:off+4],'little')
            op=w&127; f=(w>>12)&7; rs1=(w>>15)&31
            if op==3 and f==5:
                rd=(w>>7)&31; addr=(regs[rs1]+signed(w>>20,12))&M
                value=mem[addr]|(mem[(addr+1)&M]<<8)
                regs[rd]=value; reads.append((addr,value)); pc+=4
            elif op==0x63 and f==0:
                rs2=(w>>20)&31
                imm=(((w>>31)&1)<<12 | ((w>>7)&1)<<11 | ((w>>25)&63)<<5 | ((w>>8)&15)<<1)
                pc=(pc+signed(imm,13))&M if regs[rs1]==regs[rs2] else pc+4
            else: raise ValueError('unsupported instruction')
        regs[0]=0
    raise ValueError('instruction limit')
