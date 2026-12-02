#!/usr/bin/env python3
"""Limited post-B3DA caller decoding, ordinary synthetic byte RAM only."""
import hashlib
import json
import verify_compiled as v

START=0x13a32
CODE=bytes.fromhex('9377750013975700834751020d812303a102fd8bd98fa302f102')
MASK=0xffffffff


def need(ok,message):
    if not ok: raise ValueError(message)


def code_from(image):
    need(hashlib.sha256(image).hexdigest()==v.verify.IMAGE_SHA256,'image identity')
    part=image[START-0x8000:START-0x8000+len(CODE)]
    need(part==CODE,'caller bytes')
    return part


def execute(code,h,old,sp=0x20010000):
    """Subset decoder only, stop before next call; loads and stores cannot fault."""
    regs=[0]*32; regs[2]=sp&MASK; regs[10]=h&MASK
    mem={(sp+37)&MASK:old&255,(sp+38)&MASK:0}
    events=[]; pc=0
    while pc<len(code):
        need(pc+2<=len(code),'truncated instruction')
        half=int.from_bytes(code[pc:pc+2],'little')
        if half&3!=3:
            if half==0x810d: regs[10]>>=3
            elif half==0x8bfd: regs[15]&=31
            elif half==0x8fd9: regs[15]|=regs[14]
            else: raise ValueError('unsupported compressed instruction')
            pc+=2; continue
        need(pc+4<=len(code),'truncated instruction')
        ins=int.from_bytes(code[pc:pc+4],'little'); op=ins&127
        rd=(ins>>7)&31; f3=(ins>>12)&7; rs1=(ins>>15)&31; rs2=(ins>>20)&31
        imm=ins>>20; imm=imm-4096 if imm&0x800 else imm
        if op==0x13 and f3==7:
            regs[rd]=regs[rs1]&imm&MASK
        elif op==0x13 and f3==1 and ins>>25==0:
            regs[rd]=(regs[rs1]<<(rs2&31))&MASK
        elif op==3 and f3==4:
            addr=(regs[rs1]+imm)&MASK; need(addr in mem,'unmapped load')
            regs[rd]=mem[addr]; events.append(('read',addr,mem[addr]))
        elif op==0x23 and f3==0:
            offset=((ins>>25)<<5)|((ins>>7)&31)
            offset=offset-4096 if offset&0x800 else offset
            addr=(regs[rs1]+offset)&MASK; value=regs[rs2]&255
            mem[addr]=value; events.append(('write',addr,value))
        else: raise ValueError('unsupported instruction')
        regs[0]=0; pc+=4
    need(pc==len(code),'instruction boundary')
    return mem,events


def oracle(h,old,sp):
    a=(sp+37)&MASK; b=(sp+38)&MASK
    low=(old&31)|((h&7)<<5); high=(h>>3)&255
    return {a:low,b:high},[('read',a,old&255),('write',b,high),('write',a,low)]


def experiment():
    code=code_from(v.IMAGE.read_bytes()); count=0
    for h in range(65536):
        for old in (0,31,160,255):
            need(execute(code,h,old)==oracle(h,old,0x20010000),'oracle mismatch')
            count+=1
    for old in range(256):
        for h in (0,7,8,2047,2048,65535):
            for sp in (0,0xffffffdb,0xffffffff):
                need(execute(code,h,old,sp)==oracle(h,old,sp),'wrap mismatch')
                count+=1
    return {'cases':count,'instruction_bytes':code.hex(),
            'limitation':'post-call synthetic RAM projection; no provider or device execution'}

if __name__=='__main__':
    print(json.dumps(experiment(),indent=2))
