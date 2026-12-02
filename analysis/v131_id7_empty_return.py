"""Empty second dequeue slice; synthetic handler frame, inherited data RAM."""
from collections import ChainMap

def run(code,ram,event,pending=None,after=None):
    m=ChainMap({},ram); sp=0x2000f000; stop=0x2000090c
    def put(p,n,v):m.update({p+i:v>>(8*i)&255 for i in range(n)})
    def get(p,n):return sum(m[p+i]<<(8*i) for i in range(n))
    def check(ok):
        if not ok:raise ValueError('second dequeue mismatch')
    slot=get(0x200031e4,4)+14; check(get(0x20003198,4)==0 and m[0x200033ac]==7 and m[0x2000319d]==8)
    if pending is not None:put(slot,2,pending)
    old=get(slot,2);put(sp+24,4,0x20003000);put(sp+140,4,stop)
    for i,off in enumerate(range(136,91,-4)):put(sp+off,4,0x11110000+i)
    # Synthetic saved scheduler s0/s2/s3/s4/s5, as in the selected dispatch.
    for off in (136,128,124,116):put(sp+off,4,0x20003000)
    put(sp+120,4,0x2000319c)
    put(sp+132,4,0x20003234)  # s1 after scheduler setup at 0x200007ee
    r={'sp':sp,'s2':event,'zero':0,**{'s'+str(i):0 for i in (0,1,3)}};pc=0x46674;vis=[];changes=[]
    for _ in range(150):
        if pc==stop:break
        at=pc;n,o,x=code[pc];pc+=n;t=x[0];v=lambda k:r[k] if k in r else int(k,0)
        if at in (0x2000028c,0x4358a,0x43a06,0x46682,0x46610):vis.append((at,r['a0']))
        if o in ('lw','lbu','lhu','sw','sh'):
            d,b=x[1][:-1].split('(');p=r[b]+int(d);w={'lw':4,'lbu':1,'lhu':2,'sw':4,'sh':2}[o]
            if o.startswith('l'):r[t]=get(p,w)
            else:
                put(p,w,r[t]);
                if p==slot:changes.append((at,get(p,w)))
        elif o in ('li','mv','add','addi','lui','auipc','slli','not','and','or','xor'):
            a=v(x[1]);b=v(x[2]) if len(x)>2 else 0
            z=a+b if o in ('li','mv','add','addi') else (a<<12)+(at if o=='auipc' else 0) if o in ('lui','auipc') else a<<b if o=='slli' else ~a if o=='not' else a&b if o=='and' else a|b if o=='or' else a^b;r[t]=z&0xffffffff
        elif o in ('bnez','beqz','bleu','beq','bne'):
            a=r[t];b=v(x[1]) if len(x)==3 else 0
            if {'bnez':a!=0,'beqz':a==0,'bleu':a<=b,'beq':a==b,'bne':a!=b}[o]:pc=v(x[-1])
        elif o=='jal':r['ra']=pc;pc=v(x[-1])
        elif o=='jalr':d,b=t[:-1].split('(');dest=(r[b]+int(d))&0xfffffffe;r['ra']=pc;pc=dest
        elif o=='j':pc=v(t)
        elif o=='ret':pc=r['ra']&~1
        elif o!='fence.i':raise ValueError((at,o))
    check(pc==stop and vis==[(0x2000028c,7),(0x4358a,7),(0x43a06,6),(0x46682,0),(0x46610,0x8000)] and changes==[(0x435bc,old&0x7fff)] and r['a0']==event&0x7fff and r['sp']==sp+144 and get(0x200031dc,2)==0x8000)
    if after is not None:after(m,r)
    return r['a0'],get(slot,2)
