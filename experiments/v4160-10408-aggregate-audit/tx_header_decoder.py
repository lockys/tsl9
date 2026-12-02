#!/usr/bin/env python3
"""Limited TX header RV32 decoder; no CPU, fault, or device emulation."""
import importlib.util
from pathlib import Path
s=importlib.util.spec_from_file_location('txmap',Path(__file__).with_name('tx_instruction_map.py'))
m=importlib.util.module_from_spec(s); s.loader.exec_module(m)
MASK=0xffffffff

def run(blob,registers,memory):
    r=registers.copy(); mem=memory.copy(); events=[]; pc=0x8ace
    while pc<0x8b0a:
        off=pc-m.START; h=int.from_bytes(blob[off:off+2],'little')
        if h&3!=3:
            if h==0x7761: r[14]=0xffff8000
            elif h==0x0799: r[15]=(r[15]+6)&MASK
            elif h==0x97b6: r[15]=(r[15]+r[13])&MASK
            elif h==0x95ce: r[11]=(r[11]+r[19])&MASK
            elif h==0x972e: r[14]=(r[14]+r[11])&MASK
            elif h==0x4581: r[11]=0
            else: raise ValueError(f'unsupported header compressed {h:04x} at {pc:x}')
            pc+=2; continue
        w=int.from_bytes(blob[off:off+4],'little')
        op,rd,fn,a,b=w&127,(w>>7)&31,(w>>12)&7,(w>>15)&31,(w>>20)&31
        imm=(w>>20); imm-=4096 if imm&2048 else 0
        if op==0x17: r[rd]=(pc+(w&0xfffff000))&MASK
        elif op==0x13 and fn==0: r[rd]=(r[a]+imm)&MASK
        elif op==0x13 and fn==4: r[rd]=(r[a]^imm)&MASK
        elif op==0x13 and fn==7: r[rd]=r[a] & (imm&MASK)
        elif op==0x13 and fn==5 and w>>25==0: r[rd]=r[a]>>b
        elif op==0x33 and fn==0 and w>>25==1: r[rd]=(r[a]*r[b])&MASK
        elif op==0x23 and fn in (0,1):
            imm=((w>>25)<<5)|((w>>7)&31); imm-=4096 if imm&2048 else 0
            addr=(r[a]+imm)&MASK; width=1 if fn==0 else 2; value=r[b]&((1<<(8*width))-1)
            for i in range(width): mem[(addr+i)&MASK]=(value>>(8*i))&255
            events.append(('write',addr,width,value))
        else: raise ValueError(f'unsupported header opcode {w:08x} at {pc:x}')
        r[0]=0; pc+=4
    m.need(pc==0x8b0a,'header boundary')
    return r,mem,events
