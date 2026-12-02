"""Follow allocator and caller until first unavailable neighbor or null exit (V1.31)."""
from collections import ChainMap
C=0x20003350
M=0xffffffff


def follow(code,r,mem,pc=0x20000040,*,return_pc=None):
    if return_pc is not None and (pc!=0x20000040 or r['ra']!=return_pc):raise ValueError('allocator entry/continuation')
    ptr=None; reads=[]; stores=[]
    def v(k):return r[k] if k in r else int(k,0)
    for _ in range(240):
        if return_pc is not None and pc==return_pc:return r['a0']
        if pc==0x4db18:ptr=r['a0']
        if pc==0x4db3e:
            if ptr!=0 or reads or stores!=[(0x20003310,0)]:raise ValueError('null caller')
            return ptr
        at=pc;w,op,x=code[pc];pc+=w;t=x[0]
        if op in ('lw','lhu','lbu','sw','sh'):
            d,b=x[1][:-1].split('(');p=(r[b]+int(d))&M;n={'lw':4,'lhu':2,'lbu':1,'sw':4,'sh':2}[op]
            if op.startswith('s'):
                if ptr is not None:stores.append((p,r[t]))
                for i in range(n):mem[p+i]=r[t]>>(8*i)&255
            else:
                if ptr is not None:reads.append((at,p,n))
                try:r[t]=sum(mem[p+i]<<(8*i) for i in range(n))
                except KeyError as e:
                    if (ptr and e.args==(C+1,) and reads==[(0x4db22,C,1),(0x4db2a,C+1,1)] and stores==[(0x20003310,ptr)] and r['a2']==mem[C]):return ptr
                    raise
        elif op in ('ret','j'):pc=r['ra']&~1 if op=='ret' else v(t)
        elif op in ('beqz','bnez','bne','bltu','bleu'):
            a=r[t];b=0 if len(x)==2 else v(x[1]);take={'beqz':a==0,'bnez':a!=0,'bne':a!=b,'bltu':a<b,'bleu':a<=b}[op]
            if take:pc=v(x[-1])
        elif op!='fence.i':
            a=v(x[1]);b=v(x[2]) if len(x)>2 else 0
            if op=='lui':z=a<<12
            elif op=='li':z=a
            elif op in ('add','addi'):z=a+b
            elif op=='sub':z=a-b
            elif op=='andi':z=a&b
            elif op=='slli':z=a<<(b&31)
            elif op=='srli':z=a>>(b&31)
            else:raise ValueError((hex(at),op))
            r[t]=z&M
    raise ValueError('step bound')


def outcomes(code,gate,regs,mem,after_neighbor=None):
    if C in mem or C+1 in mem:raise ValueError('expected sparse count pair')
    result=[]
    for n in range(1,256):
        m=ChainMap({C:n},mem);pc,r,reads=gate(code,regs,m)
        if (pc,r['a0'],r['a1'],reads)!=(0x20000040,16*n,0x4c04,[C]):raise ValueError('request')
        p=follow(code,r,m)
        if p and (not 0x2000418c<=p<=0x2000b18c-16*n or bytes(m[p-2+i] for i in range(2))!=b'\x04\x4c'):raise ValueError('returned block')
        if after_neighbor and n in (1,3,4,255):
            for neighbor in (0,1,250,251,255):after_neighbor(code,r,m,p,n,neighbor)
        if n==1:
            # Counterfactual caller return only. Do not classify it as allocator failure.
            control=r.copy();control['a0']=0
            if follow(code,control,ChainMap({},m),0x4db18)!=0:raise ValueError('null control')
        result.append(p)
    return result
