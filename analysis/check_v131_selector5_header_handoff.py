"""V1.31 reference segment. Conditional Xwchc, synthetic disjoint RAM, no hardware."""
from pathlib import Path
from hashlib import sha256
import sys
b=Path(sys.argv[1]).read_bytes()
def ck(x):
    if not x:raise ValueError('header handoff mismatch')
ck(sha256(b).hexdigest()=='133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22')
def sx(x,n):return (x^(1<<(n-1)))-(1<<(n-1))
def case(header,length,changed=None):
    sp=0x2000ff50;p=0x20004820;ident=0x1234;r=[0]*32;r[2]=sp;r[8]=ident;m={};stores=[];reads=[]
    def put(a,n,v):m.update({a+i:v>>(8*i)&255 for i in range(n)})
    def get(a,n):return sum(m[a+i]<<(8*i) for i in range(n))
    put(sp+24,2,5);put(sp+26,2,length);put(sp+28,4,p);put(p,4,header);pc=0x4e1c2
    for _ in range(60):
        if pc in (0x4e22c,0x4e1f0,0x4e20c,0x4df54,0x4e084):break
        if pc==0x4e214 and changed is not None:put(sp+28,4,changed) # diagnostic injection only
        at=pc;i=pc-0x40000;h=int.from_bytes(b[i:i+2],'little');q=h&3;f=h>>13;rd=h>>7&31;c=8+(h>>2&7);a=8+(h>>7&7);pc+=2
        if q==3:
            w=int.from_bytes(b[i:i+4],'little');pc+=2
            if w&127==99:
                v,t=r[w>>15&31],r[w>>20&31];k=w>>12&7
                take={0:v==t,1:v!=t,7:v>=t}[k];off=w>>31<<12|(w>>7&1)<<11|(w>>25&63)<<5|(w>>8&15)<<1
                if take:pc=at+sx(off,13)
            elif w&127==111:
                off=w>>31<<20|(w>>12&255)<<12|(w>>20&1)<<11|(w>>21&1023)<<1;r[rd]=pc;pc=at+sx(off,21)
            else:raise ValueError(hex(at))
        elif h==0x8082:pc=r[1]&~1
        elif h&0xf803==0x8000: # Xwchc stack access
            kind=h>>5&3;size=(1,2,1,2)[kind];off=h>>7&15 if size==1 else 2*(h>>8&7)+16*(h>>7&1)
            if kind>=2:raise ValueError(hex(at))
            r[c]=get(sp+off,size)
        elif q in (0,2) and f in (1,5):
            size=1 if q==0 else 2;off=8*(h>>10&(3 if q==0 else 7))+2*(h>>5&3)+(h>>12&1 if q==0 else 0);addr=r[a]+off
            if f==1:r[c]=get(addr,size);reads.append(addr)
            else:put(addr,size,r[c]);stores.append((addr,size))
        elif q==2 and f==2:r[rd]=get(sp+64*(h>>2&3)+4*(h>>4&7)+32*(h>>12&1),4)
        elif q==0 and f==0:r[c]=sp+64*(h>>7&15)+16*(h>>11&3)+8*(h>>5&1)+4*(h>>6&1)
        elif q==1 and f in (6,7):
            off=(h>>12&1)<<8|(h>>5&3)<<6|(h>>2&1)<<5|(h>>10&3)<<3|(h>>3&3)<<1
            if (r[a]!=0)==(f==7):pc=at+sx(off,9)
        elif q==1 and f in (0,2):r[rd]=((r[rd] if f==0 else 0)+sx((h>>12&1)<<5|(h>>2&31),6))&0xffffffff
        elif h==0x07a2:r[15]<<=8
        elif h==0x8fd9:r[15]|=r[14]
        elif h==0x8b85:r[15]&=1
        elif h==0x8522:r[10]=r[8]
        else:raise ValueError(hex(at))
    else:raise ValueError('step limit')
    if length<4:ck(pc==0x4e22c and not reads and not stores);return
    ck(reads==[p,p+1,p+3,p+2] and stores==[(sp+12,1),(sp+13,1),(sp+14,2)] and get(sp+12,4)==header)
    n=header>>16
    if n>23:ck(pc==0x4e1f0)
    elif length!=n+4:ck(pc==0x4e20c)
    else:ck(pc==(0x4e084 if header&1 else 0x4df54) and r[10:13]==[ident,sp+12,(p if changed is None else changed)+4])
for n in (0,1,19,23,24,256,65535):
    for cmd in range(256):
        for length in (3,4,23,27,28):case(n<<16|0xa500|cmd,length)
case(0x13a502,23,0x20004940);case(0x17a503,27,0x20004940)
print('PASS: 8960 header/length cases and 2 changed-slot controls; ordered 4-byte header reads, stack writes and both handoffs')
