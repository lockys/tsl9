"""Replay only the reference RAM release leaf on the dequeued message fixture.
Caller has already cleared the synthetic IO control word. No hardware semantics.
"""
from collections import ChainMap


def replay(code,ram,msg,after=None):
    io=0x4002420c;acct=0x200031a2;mask=0xffffffff
    m=ChainMap({io+i:0 for i in range(4)},ram)
    def get(p,n):return sum(m[p+i]<<(8*i) for i in range(n))
    r={'zero':0,'ra':0x43200,'a0':msg};pc=0x20000110;writes=[];p=msg-8;h=p-8
    size=get(h+4,2);old=get(acct,2);tag=get(h+6,2)
    if tag!=0xf020 or size<40:raise ValueError('not message allocation')
    for _ in range(512):
        if pc==0x43200:break
        at=pc;n,op,x=code[pc];pc+=n;t=x[0];v=lambda k:r[k] if k in r else int(k,0)
        if op in ('lw','lhu','lbu','sw','sh','sb'):
            d,b=x[1][:-1].split('(');q=(r[b]+int(d))&mask;n={'lw':4,'lhu':2,'lbu':1,'sw':4,'sh':2,'sb':1}[op]
            if op[0]=='l':r[t]=get(q,n)
            else:
                z=r[t]&((1<<(8*n))-1);writes.append((at,q,n,z));m.update({q+i:z>>(8*i)&255 for i in range(n)})
        elif op in ('j','ret'):pc=v(t) if op=='j' else r['ra']&~1
        elif op in ('beq','bne','bnez','bltu','bleu'):
            a=r[t];b=v(x[1]) if len(x)==3 else 0
            if {'beq':a==b,'bne':a!=b,'bnez':a!=0,'bltu':a<b,'bleu':a<=b}[op]:pc=v(x[-1])
        elif op!='fence.i':
            a=v(x[1]);b=v(x[2]) if len(x)>2 else 0
            if op in ('li','mv','add','addi'):z=a+b
            elif op=='lui':z=a<<12
            elif op=='slli':z=a<<(b&31)
            elif op=='srli':z=a>>(b&31)
            else:raise ValueError((at,op))
            r[t]=z&mask
    if pc!=0x43200 or (0x20000178,h+6,2,0) not in writes or get(h+6,2)!=0:raise ValueError('release selection')
    delta=(get(acct,2)-old)&65535
    if delta!=size+8*sum(at in (0x200001aa,0x200001d6) for at,_,_,_ in writes):raise ValueError('accounting')
    if any(addr<p+40 and addr+n>p for _,addr,n,_ in writes):raise ValueError('unexpected payload write')
    f=sum(ram[h+i]<<(8*i) for i in range(4));end=sum(ram[f+i]<<(8*i) for i in range(4));rest=ram[f+4]+256*ram[f+5]
    if not (f==p+40 and ram[f+6]==ram[f+7]==0 and get(h,4)==end and get(h+4,2)==40+8+rest and size==40 and delta==48):raise ValueError('not expected next-only merge')
    if after is not None:after(m)
    return p,(size,delta,tuple(hex(at) for at,_,_,_ in writes))
