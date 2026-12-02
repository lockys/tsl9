#!/usr/bin/env python3
"""Static standard-RV32 continuation after initializer; no CPU or device execution."""
import probe

# Fixed instruction bytes and manually audited explicit GPR operands. The two
# callees are straight-line, with no calls or branches before their returns.
LEDGER = (
 (0x1973c,'9387c106','addi a5,gp,108',(3,),(15,)),
 (0x19740,'9c43','c.lw a5,0(a5)',(15,),(15,)),
 (0x19742,'37177a00','lui a4,0x7a1',(),(14,)),
 (0x19746,'13070720','addi a4,a4,512',(14,),(14,)),
 (0x1974a,'b3d7e702','divu a5,a5,a4',(15,14),(15,)),
 (0x1974e,'93f7f70f','andi a5,a5,255',(15,),(15,)),
 (0x19752,'238ff116','sb a5,382(gp)',(15,3),()),
 (0x19756,'1307803e','addi a4,zero,1000',(0,),(14,)),
 (0x1975a,'b387e702','mul a5,a5,a4',(15,14),(15,)),
 (0x1975e,'239ef116','sh a5,380(gp)',(15,3),()),
 (0x19762,'8280','c.jr ra',(1,),()),
 (0x9f4c,'1567','c.lui a4,5',(),(14,)),
 (0x9f4e,'b7370040','lui a5,0x40003',(),(15,)),
 (0x9f52,'13075755','addi a4,a4,1365',(14,),(14,)),
 (0x9f56,'98c3','c.sw a4,0(a5)',(14,15),()),
 (0x9f58,'0d47','c.li a4,3',(),(14,)),
 (0x9f5a,'d8c3','c.sw a4,4(a5)',(14,15),()),
 (0x9f5c,'1307c05d','addi a4,zero,1500',(0,),(14,)),
 (0x9f60,'98c7','c.sw a4,8(a5)',(14,15),()),
 (0x9f62,'2d67','c.lui a4,11',(),(14,)),
 (0x9f64,'1307a7aa','addi a4,a4,-1366',(14,),(14,)),
 (0x9f68,'98c3','c.sw a4,0(a5)',(14,15),()),
 (0x9f6a,'3567','c.lui a4,13',(),(14,)),
 (0x9f6c,'1307c7cc','addi a4,a4,-820',(14,),(14,)),
 (0x9f70,'98c3','c.sw a4,0(a5)',(14,15),()),
 (0x9f72,'8280','c.jr ra',(1,),()),
)
CALLS=((0x9258,0x9a42,0x925c),(0x925c,0x1973c,0x9260),(0x9260,0x9f4c,0x9264),(0x9264,0x131c2,0x9268))
# At 0x131ce a2 is replaced; a3 is not referenced before the indirect call.
PREFIX=((0x131c2,'b7070400'),(0x131c6,'fc47'),(0x131c8,'4111'),
        (0x131ca,'b7850708'),(0x131ce,'13060007'),(0x131d2,'06c6'),
        (0x131d4,'938505a0'),(0x131d8,'1795ff1f'),(0x131dc,'1305450c'),
        (0x131e0,'8297'))

def check(data):
    for pc,target,ret in CALLS:
        probe.require(probe.jal(data,pc)==(1,target,ret),'call %#x'%pc)
    ends={0x1973c:0x19764,0x9f4c:0x9f74}
    pc=None
    for addr,raw,description,reads,writes in LEDGER:
        if addr in ends: pc=addr
        probe.require(pc==addr,'ledger gap')
        blob=bytes.fromhex(raw)
        probe.require(data[addr-probe.BASE:addr-probe.BASE+len(blob)]==blob,'instruction %#x'%addr)
        probe.require(not ({12,13}&(set(reads)|set(writes))),'a2/a3 operand')
        pc+=len(blob)
        if description=='c.jr ra':
            probe.require(pc in ends.values(),'bad end')
    pc=0x131c2
    for addr,raw in PREFIX:
        probe.require(pc==addr,'prefix gap')
        blob=bytes.fromhex(raw)
        probe.require(data[addr-probe.BASE:addr-probe.BASE+len(blob)]==blob,'prefix %#x'%addr)
        pc+=len(blob)
    probe.require(pc==0x131e2,'prefix end')
    return pc

def main():
    data=probe.BIN.read_bytes(); probe.check_identity(data); check(data)
    mutations=0
    for addr,raw,*_ in LEDGER:
        for i in range(len(bytes.fromhex(raw))):
            changed=bytearray(data); changed[addr-probe.BASE+i]^=1
            try: check(changed)
            except ValueError as exc: probe.require(str(exc)=='instruction %#x'%addr,'wrong mutation rejection')
            else: raise ValueError('mutation accepted')
            mutations+=1
    for addr,raw in PREFIX:
        for i in range(len(bytes.fromhex(raw))):
            changed=bytearray(data); changed[addr-probe.BASE+i]^=1
            try: check(changed)
            except ValueError as exc: probe.require(str(exc)=='prefix %#x'%addr,'wrong prefix rejection')
            else: raise ValueError('prefix mutation accepted')
            mutations+=1
    for pc,_,_ in CALLS:
        changed=bytearray(data); changed[pc-probe.BASE+1]^=0x10
        try: check(changed)
        except ValueError: pass
        else: raise ValueError('JAL mutation accepted')
    print('PASS: 4 JAL edges, %d fixed instructions, %d instruction-byte mutations and 4 JAL mutations rejected'%(len(LEDGER)+len(PREFIX),mutations))
    print('Conditional path: a2 overwritten at 0x131ce; inherited a3 reaches indirect call 0x131e0.')
    print('Not a physical MMIO, asynchronous interrupt, caller reachability or ABI proof.')
if __name__=='__main__': main()
