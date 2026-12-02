"""Control-flow slice: injected allocator outcome, successful copy, synthetic MMIO.
No execution from initialization into this reader, and no queue operation modeled.
"""
from collections import ChainMap


def verify(code, inherited):
    def need(ok):
        if not ok: raise ValueError('ID7 message path')
    count=0x2000319d; io=0x4002420c; ptr=0x21000000; sp=0x22000000
    need(inherited[count]==8 and inherited[0x2000332e]==7)
    for result,live,end in [(0,8,0x4dffe),(ptr,8,0x4325a),(ptr,7,0x43242)]:
        m=ChainMap({},inherited); m[count]=live
        r=dict(a0=m[0x2000332e],a1=33,a2=0,a3=1,a4=2,a5=sp+8,sp=sp,ra=0x4dffe,s0=8,s1=9,s2=10,zero=0)
        def val(s):return r[s] if s in r else int(s,0)
        def addr(s):
            off,b=s[:-1].split('(');return (int(off)+r[b])&0xffffffff
        def store(p,w,v):m.update({p+i:v>>(8*i)&255 for i in range(w)})
        pc=0x4e2ee; alloc=[]; copy=[]; send=[]; loads=[]
        for _ in range(96):
            if pc in (0x4dffe,0x4325a,0x43242):break
            if pc==0x43208:send.append((r['a0'],r['a1']))
            at=pc;n,o,x=code[pc];pc+=n;t=x[0]
            if o in ('li','mv','addi','lui','auipc'):
                a=val(x[1]); z=(a<<12)+(at if o=='auipc' else 0) if o in ('auipc','lui') else a+(val(x[2]) if o=='addi' else 0);r[t]=z&0xffffffff
            elif o in ('lw','lbu'):
                p=addr(x[1]);w=4 if o=='lw' else 1;loads.append(p);r[t]=sum(m[p+i]<<(8*i) for i in range(w))
            elif o in ('sw','sh','sb'):store(addr(x[1]),{'sw':4,'sh':2,'sb':1}[o],r[t])
            elif o=='jalr':
                dst=addr(t)&~1;r['ra']=pc
                if dst==0x20000236:alloc.append(r['a0']);r['a0']=result
                elif dst==0x20000332:copy.append(tuple(r[k] for k in ('a0','a1','a2')));r['a0']=ptr+8
                else:raise ValueError(hex(dst))
            elif o=='ret':pc=r['ra']&~1
            elif o=='j':pc=val(t)
            elif o in ('beqz','bnez','bleu','bltu'):
                a=val(t);b=val(x[1]) if len(x)==3 else 0
                if {'beqz':a==0,'bnez':a!=0,'bleu':a<=b,'bltu':a<b}[o]:pc=val(x[-1])
            elif o!='fence.i':raise ValueError(o)
        need(pc==end and alloc==[32] and loads.count(count)==int(bool(result)))
        need(send==([(7,ptr)] if result else []) and copy==([(ptr+8,sp+8,24)] if result else []))
        if not result:need((r['a0'],r['sp'],r['s0'],r['s1'])==(0,sp,8,9))
    return 3
