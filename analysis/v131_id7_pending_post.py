"""Continue an already enqueued ID7 message into the reference post routine.
Caller provides a byte-checked V1.31/Xwchc instruction map and inherited state.
Only the two controls replace RAM bytes. End at the return to 0x43292.
"""
from collections import ChainMap

def verify(code, entry, memory, after=None):
    def need(v):
        if not v: raise ValueError('ID7 post mismatch')
    def load(m,p,n):return sum(m[p+i]<<(i*8) for i in range(n))
    count=0x2000319d; base=0x200031e4; io=0x4002420c
    dest=load(memory,base,4)+14; original=load(memory,dest,2)
    need((entry['ra'],entry['a0'],entry['a1'],memory[count])==(0x43292,7,0x8000,8))
    for patch in ({},{dest:0x35,dest+1:0xa1},{count:7}):
        m=ChainMap(dict(patch),memory); r=entry.copy(); pc=0x4354a; reads=[]; writes=[]
        prior=load(m,dest,2); allowed=m[count]>7; sample=load(m,io,4)
        def addr(x):off,b=x[:-1].split('(');return (r[b]+int(off))&0xffffffff
        for _ in range(24):
            if pc==0x43292:break
            at=pc;w,op,x=code[pc];pc+=w;t=x[0]
            if op in ('lw','lbu','lhu'):
                p=addr(x[1]);z={'lw':4,'lbu':1,'lhu':2}[op];r[t]=load(m,p,z);reads.append((p,z))
            elif op in ('sw','sh'):
                p=addr(x[1]);z=4 if op=='sw' else 2;v=r[t]&((1<<(8*z))-1);writes.append((at,p,z,v));m.update({p+i:(v>>(i*8))&255 for i in range(z)})
            elif op=='bleu':
                if r[t]<=r[x[1]]:pc=int(x[2],0)
            elif op=='ret':pc=r['ra']&~1
            elif op=='lui':r[t]=int(x[1],0)<<12
            elif op=='li':r[t]=int(x[1],0)
            elif op=='slli':r[t]=(r[x[1]]<<int(x[2],0))&0xffffffff
            elif op=='add':r[t]=(r[x[1]]+r[x[2]])&0xffffffff
            elif op=='or':r[t]=r[x[1]]|r[x[2]]
            elif op!='fence.i':raise ValueError((at,op))
        need(pc==0x43292 and r['a0']==(0 if allowed else 3))
        need(reads==[(io,4),(count,1)]+([(base,4),(dest,2)] if allowed else []))
        need(writes==[(0x43552,io,4,0)]+([(0x43578,dest,2,prior|0x8000)] if allowed else [])+[(0x4357a if allowed else 0x43582,io,4,sample)])
        if not patch and after is not None:after(m)
    return dest,original,original|0x8000
