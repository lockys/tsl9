#!/usr/bin/env python3
"""Static exact-byte ledger for the caller continuation; no device execution."""
import probe

# Register usage is manually decoded under standard RV32I/RVC. PC addresses
# are firmware addresses, not offsets into the raw file.
LEDGER = (
 (0x9a96,'b7e700e0','lui a5,0xe000e',(),(15,)),
 (0x9a9a,'a3860742','sb zero,1069(a5)',(0,15),()),
 (0x9a9e,'0967','lui a4,0x2',(),(14,)),
 (0x9aa0,'23a2e710','sw a4,260(a5)',(14,15),()),
 (0x9aa4,'13070002','addi a4,zero,32',(0,),(14,)),
 (0x9aa8,'2382e742','sb a4,1060(a5)',(14,15),()),
 (0x9aac,'4147','c.li a4,16',(),(14,)),
 (0x9aae,'23a2e710','sw a4,260(a5)',(14,15),()),
 (0x9ab2,'13070003','addi a4,zero,48',(0,),(14,)),
 (0x9ab6,'a383e742','sb a4,1063(a5)',(14,15),()),
 (0x9aba,'13070008','addi a4,zero,128',(0,),(14,)),
 (0x9abe,'23a2e710','sw a4,260(a5)',(14,15),()),
 (0x9ac2,'73200980','csrs 0x800,s2',(18,),()),
 (0x9ac6,'b240','c.lwsp ra,12(sp)',(2,),(1,)),
 (0x9ac8,'2244','c.lwsp s0,8(sp)',(2,),(8,)),
 (0x9aca,'9244','c.lwsp s1,4(sp)',(2,),(9,)),
 (0x9acc,'0249','c.lwsp s2,0(sp)',(2,),(18,)),
 (0x9ace,'4101','c.addi sp,16',(2,),(2,)),
 (0x9ad0,'8280','c.jr ra',(1,),()),
)

def check_ledger(data):
    pc=0x9a96
    for address, raw, text, reads, writes in LEDGER:
        probe.require(address==pc,'ledger gap')
        b=bytes.fromhex(raw)
        probe.require(data[address-probe.BASE:address-probe.BASE+len(b)]==b,'tail instruction %#x'%address)
        probe.require(not ({12,13} & (set(reads)|set(writes))),'a2/a3 used')
        pc+=len(b)
    probe.require(pc==0x9ad2,'tail end')
    return pc

def main():
    data=probe.BIN.read_bytes()
    probe.check_identity(data)
    check_ledger(data)
    # Isolate exact byte validation from the full-image identity check.
    for address,raw,*_ in LEDGER:
        for i in range(len(bytes.fromhex(raw))):
            altered=bytearray(data); altered[address-probe.BASE+i]^=1
            try: check_ledger(altered)
            except ValueError as exc:
                probe.require(str(exc)=='tail instruction %#x'%address,'wrong rejection')
            else: raise ValueError('mutation accepted')
    print('PASS: 19 fixed instructions, 60 byte mutations rejected; no a2/a3 operands')
    print('Conditional straight-line observation: a2/a3 remain different at ret,')
    print('assuming successful accesses and no asynchronous register changes.')
    print('Not a device, interrupt, CSR, or caller-observability proof.')
if __name__=='__main__': main()
