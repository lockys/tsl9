#!/usr/bin/env python3
"""Limited 0x1984e caller projection with shared synthetic memory.

Starts after preceding code and stops before helper execution. No device,
interrupt, real MMIO, entry reachability, or exhaustive caller claim.
"""
import probe

START=0x1984e
LEDGER=(('8545','li a1,1'),('13050020','li a0,512'),('3ec2','store 4'),
 ('dc4c','load 28'),('37240140','lui s0,0x40012'),('3ec4','store 8'),
 ('9c50','load 32'),('3ec6','store 12'),('dc50','load 36'),('3ec8','store 16'),
 ('9c54','load 40'),('3eca','store 20'),('9c5c','load 56'),('3ecc','store 24'),
 ('eff07f8b','jal 19124'))
MASK=0xffffffff

def require(ok,msg):
    if not ok: raise ValueError(msg)

def project(image,regs,mem):
    require(len(regs)==32,'register count')
    r=list(regs); m=dict(mem); events=[]; pc=START
    for h,op in LEDGER:
        expected=bytes.fromhex(h); actual=image[pc-probe.BASE:pc-probe.BASE+len(expected)]
        require(actual==expected,'instruction at %#x'%pc)
        if op=='li a1,1': r[11]=1
        elif op=='li a0,512': r[10]=512
        elif op=='lui s0,0x40012': r[8]=0x40012000
        elif op.startswith('load '):
            address=(r[9]+int(op[5:]))&MASK
            require(address in m and 0<=m[address]<=MASK,'unmapped read %#x'%address)
            r[15]=m[address]; events.append(('read',address,r[15]))
        elif op.startswith('store '):
            address=(r[2]+int(op[6:]))&MASK
            m[address]=r[15]; events.append(('write',address,r[15]))
        else:
            require(probe.jal(image,pc)==(1,0x19124,0x19872),'JAL')
            r[1]=0x19872; return r,m,events
        pc+=len(expected)
    raise ValueError('missing call')

def main():
    image=probe.BIN.read_bytes(); probe.check_identity(image)
    for name in probe.WINDOWS: probe.check_window(image,name)
    for s1,sp in ((0x20000040,0x20001000),(0x20000040,0x20000058),(0xffffffe8,0xfffffff0)):
        regs=[0]*32; regs[9]=s1; regs[2]=sp; regs[15]=0x11223344
        mem={(s1+off)&MASK:(0xaabb0000+off) for off in (28,32,36,40,56)}
        r,m,events=project(image,regs,mem)
        require((r[10],r[11],r[1],r[8])==(512,1,0x19872,0x40012000),'call boundary')
        require(len(events)==11 and events[0]==('write',(sp+4)&MASK,0x11223344),'event sequence')
        require([x[0] for x in events]==['write','read','write','read','write','read','write','read','write','read','write'],'event kinds')
        if sp==0x20000058:
            require(events[1]==('read',(s1+28)&MASK,0x11223344),'shared-memory alias')
        print('s1=%#x sp=%#x'% (s1,sp),'a0=%#x a1=%#x'% (r[10],r[11]),'events',len(events))
    for i in range(sum(len(bytes.fromhex(h)) for h,_ in LEDGER)):
        changed=bytearray(image); changed[START-probe.BASE+i]^=1
        try: project(changed,regs,mem)
        except ValueError as ex: require(str(ex).startswith('instruction at '),'wrong mutation failure')
        else: raise ValueError('mutation accepted')
    print('PASS: byte-ledger and shared-memory projection; all window byte mutants rejected.')
    print('Starts at 0x1984e; a1=1 assumes successful reads and no external interference.')
if __name__=='__main__': main()
