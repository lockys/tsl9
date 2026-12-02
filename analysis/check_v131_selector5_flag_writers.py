"""Bounded offline writer census: APP, V1.31 reference. Not an all-writers proof."""
from hashlib import sha256
from pathlib import Path
import sys
T=0x20002f9c

def sx(x,n):return (x^(1<<(n-1)))-(1<<(n-1))
def scan(data,va):
    hits=set()
    for i in range(0,len(data)-3,2):
        u=int.from_bytes(data[i:i+4],'little');rd=u>>7&31
        if (u&0xfffff07f)!=0x20003037 or not rd:continue
        regs={rd:0x20003000,0:0};p=i+4
        for _ in range(24):
            w=int.from_bytes(data[p:p+4],'little');d=w>>7&31;s=w>>15&31;k=w>>20;h=w&65535;q=h&3;f=h>>13;n=4 if q==3 else 2
            if p+n>len(data):break
            store=None
            if q==3:
                op=w&127;fun=w>>12&7
                if op==35 and fun<=2:store=(s,sx(w>>25<<5|(w>>7&31),12),1<<fun,k&31)
                elif op==55:regs[d]=w&0xfffff000
                elif op==19 and fun==0:
                    if s in regs:regs[d]=(regs[s]+sx(k,12))&0xffffffff
                    else:regs.pop(d,None)
                elif op in (3,19,51):regs.pop(d,None)
                else:break
            elif q==1 and f in (0,2):
                imm=sx((h>>12&1)<<5|(h>>2&31),6)
                if f==2:regs[d]=imm&0xffffffff
                elif d in regs:regs[d]=(regs[d]+imm)&0xffffffff
            elif q==1 and f==3 and d==2:regs.pop(2,None) # c.addi16sp
            elif q==2 and f==6:store=(2,(h>>7&3)*64+(h>>9&15)*4,4,h>>2&31)
            elif q==0 and f==6:store=(8+(h>>7&7),(h>>10&7)*8+(h>>6&1)*4+(h>>5&1)*64,4,8+(h>>2&7))
            elif q in (0,2) and f==5 and va!=0x8000: # conditional Xwchc
                off=8*(h>>10&(7 if q==2 else 3))+2*(h>>5&3)+(0 if q==2 else h>>12&1)
                store=(8+(h>>7&7),off,2 if q==2 else 1,8+(h>>2&7))
            else:break
            if store:
                s,off,width,src=store
                if s in regs:
                    a=(regs[s]+off)&0xffffffff
                    if a<=T<a+width:hits.add((va+p,width,None if src not in regs else regs[src]>>(8*(T-a))&255))
            regs[0]=0;p+=n
    return hits

def ck(x):
    if not x:raise ValueError('flag-writer census mismatch')
a,b=(Path(s).read_bytes() for s in sys.argv[1:]);ck([sha256(z).hexdigest() for z in (a,b)]==['0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22'])
for label,data,va in [('APP',a,0x8000),('reference',b,0x40000),('copied prefix',b[0x270:0x2b0+2957*4],0x20000000)]:
    hits=scan(data,va);print(label,hits);ck(hits==({(0x4da80,1,0)} if label=='reference' else set()))
# Replace only the source register of the observed SB with live a4=1.
x=bytearray(b[0xda78:0xda84]);x[10]|=0xe0;ck(scan(x,0x4da78)=={(0x4da80,1,1)})
print('PASS: initialization writes zero; same-site source-register control writes one')
