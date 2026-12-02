"""Resume at the missing neighbor read. Only that one byte is supplied by this control."""
from collections import ChainMap


def check(code,regs,mem,p,n,neighbor,after_request=None):
    pc=0x4db2a; r=regs.copy(); c=0x20003350; k=0x20002fa0; io=0x4002420c
    if c+1 in mem or (r['a0'],r['a2'],r['a5'],mem[c])!=(p,n,c,n):raise ValueError('not at neighbor load')
    m=ChainMap({c+1:neighbor},mem); reads=[]; writes=[]
    def val(x):return r[x] if x in r else int(x,0)
    def addr(x):
        d,b=x[:-1].split('(');return (int(d)+r[b])&0xffffffff
    def get(p,w):return sum(m[p+i]<<(8*i) for i in range(w))
    sample=get(io,4); extra=get(0x200033b4,1)
    for _ in range(16*n*5+100):
        if pc==0x20000040:break
        at=pc;z,op,x=code[pc];pc+=z;t=x[0]
        if op in ('sb','lw','lbu','sw'):
            a=addr(x[1]);w=4 if op in ('lw','sw') else 1
            if op[0]=='l':reads.append((a,w));r[t]=get(a,w)
            else:
                v=r[t]&((1<<(8*w))-1);writes.append((a,w,v))
                for i in range(w):m[a+i]=v>>(8*i)&255
        elif op in ('beqz','bnez','bne'):
            b=0 if len(x)==2 else val(x[1]);take=r[t]==b if op=='beqz' else r[t]!=b
            if take:pc=val(x[-1])
        elif op in ('jalr','ret','j'):
            dest=addr(t) if op=='jalr' else r['ra'] if op=='ret' else val(t)
            if op=='jalr':r['ra']=pc
            pc=dest&~1
        elif op!='fence.i':
            a=val(x[1]);b=val(x[2]) if len(x)>2 else 0
            if op in ('add','addi','li'):v=a+b
            elif op=='lui':v=a<<12
            elif op=='auipc':v=at+(a<<12)
            elif op=='slli':v=a<<(b&31)
            elif op=='andi':v=a&b
            else:raise ValueError((hex(at),op))
            r[t]=v&0xffffffff
    else:raise ValueError('step limit')
    total=(extra+neighbor)&255
    expected=[(k+3,1,n),(k+1,1,neighbor),(io,4,0)]+[(p+i,1,0) for i in range(16*n)]+[(io,4,sample),(k,1,total)]
    if extra!=5 or writes!=expected or reads!=[(c+1,1),(io,4),(0x200033b4,1),(k+1,1)] or (r['a0'],r['a1'],r['ra'])!=(16*total,0x4c05,0x4db60):raise ValueError('next allocation trace')
    if after_request is not None and neighbor in (250,251):
        return after_request(code,r,m,p,n)
