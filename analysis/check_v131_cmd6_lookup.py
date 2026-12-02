"""Usage: python check_v131_cmd6_lookup.py V131.bin. Conditional Xwchc RAM model."""
from hashlib import sha256
from pathlib import Path
import sys
b=Path(sys.argv[1]).read_bytes()
def ck(x):
    if not x:raise ValueError('command 6 lookup mismatch')
ck(sha256(b).hexdigest()=='133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22')
def word(pc,n):return int.from_bytes(b[pc-0x40000:pc-0x40000+n],'little')
def sx(x,n):return (x^(1<<(n-1)))-(1<<(n-1))
def run(key,other,rows):
    sp=0x2000ff00;base=0x20006308;ident=0x65ab;header=0x2000ff4c
    reg=[0]*32;reg[2]=sp;reg[8]=header;reg[18]=ident;pc=0x4df76
    mem={sp+8:key,sp+10:other,header+1:0x79,0x20002fa0:len(rows),0x20002f98:base};mem.update({base+16*i+2:v for i,v in enumerate(rows)})
    loads=[];stores=[]
    for _ in range(3000):
        if pc in (0x4ea8c,0x4ed36):break
        at=pc;h=word(pc,2);q=h&3;f=h>>13;c=8+(h>>2&7);a=8+(h>>7&7);rd=h>>7&31;pc+=2
        def read(addr):loads.append(addr);return mem[addr]
        if q==3:
            w=word(at,4);pc+=2;op=w&127;i=w>>15&31;j=w>>20&31;k=w>>12&7;imm=sx(w>>20,12)
            if op==111:reg[rd]=pc;pc=at+sx((w>>31<<20)|(w>>12&255)<<12|(w>>20&1)<<11|(w>>21&1023)<<1,21)
            elif op==55:reg[rd]=w&0xfffff000
            elif op==3 and k in (2,4):reg[rd]=read(reg[i]+imm)
            elif op==19 and k in (0,7):reg[rd]=reg[i]+imm if k==0 else reg[i]&imm
            elif op==99 and k in (0,1):
                if (reg[i]==reg[j])==(k==0):pc=at+sx((w>>31<<12)|(w>>7&1)<<11|(w>>25&63)<<5|(w>>8&15)<<1,13)
            else:raise ValueError(hex(at))
        elif h==0x8082:pc=reg[1]&~1
        elif h&0xf803==0x8000:
            idx=h>>5&3;ck(idx in (1,3));addr=sp+2*(h>>8&7)+16*(h>>7&1)
            if idx==1:reg[c]=read(addr)
            else:mem[addr]=reg[c]&65535;stores.append((addr-sp,mem[addr]))
        elif q in (0,2) and f==1:reg[c]=read(reg[a]+8*(h>>10&(7 if q==2 else 3))+2*(h>>5&3)+(h>>12&1 if q==0 else 0))
        elif q==1 and f in (0,2):reg[rd]=(reg[rd] if f==0 else 0)+sx((h>>12&1)<<5|(h>>2&31),6)
        elif q==1 and f in (6,7):
            if (reg[a]!=0)==(f==7):pc=at+sx((h>>12&1)<<8|(h>>5&3)<<6|(h>>2&1)<<5|(h>>10&3)<<3|(h>>3&3)<<1,9)
        elif h==0xb7d5:pc=0x4d5b2
        elif h&0xf003==0x8002:reg[rd]=reg[h>>2&31]
        elif h==0x0034:reg[13]=sp+8
        else:raise ValueError(hex(at))
    else:raise ValueError('step limit')
    hit=next((i for i,v in enumerate(rows) if v and v==key),None);steps=len(rows) if hit is None else hit+1
    ck(loads==[sp+8,0x20002fa0,0x20002f98]+[base+16*i+2 for i in range(steps)]+[header+1]+([sp+8,sp+10] if hit is None else []))
    if hit is None:ck(pc==0x4ed36 and stores==[(0,2),(2,key),(4,other)] and reg[10:13]==[ident,0x79,sp])
    else:ck(pc==0x4ea8c and not stores and reg[19]==base+16*hit and reg[10:15]==[ident,7,0x79,sp+8,0x4ec8a])
    return hit is not None
counts=[0,0]
for rows in ([],[0],[0,7,7,9],[0]*254+[65535],list(range(1,256))):
    for key in (0,1,7,9,255,65534,65535):
        for other in (0,0x1234,65535):counts[run(key,other,rows)]+=1
print('PASS: miss/hit traces',counts,'; first nonzero key match, hit passes field pair by pointer; miss emits three stack halfwords')
