"""Trace from the third allocator's real return to the end of the role's fill."""

def check(code, r, mem, ptr):
    pc=0x4dba0; writes=[]; reads=[]; fill=[]; io=0x4002420c
    def word(p,w): return sum(mem[p+i]<<(8*i) for i in range(w))
    def value(k): return r[k] if k in r else int(k,0)
    def addr(arg):
        off,base=arg[:-1].split('(');return (r[base]+int(off))&0xffffffff
    if (ptr,r['ra'])!=(r['a0'],pc) or not ptr: raise ValueError('expected successful third return')
    sample=word(io,4)
    if word(ptr-2,2)!=0x4c06 or word(ptr-4,2)<60: raise ValueError('allocated header')
    for _ in range(400):
        if pc==0x4dbc2: break
        if pc==0x2000039c:fill.append((r['a0'],r['a1'],r['a2'],r['ra']))
        at=pc;size,op,x=code[pc];pc+=size;t=x[0]
        if op in ('lw','lbu','sw','sb'):
            p=addr(x[1]);w=4 if op in ('lw','sw') else 1
            if op[0]=='l': reads.append((at,p,w));r[t]=word(p,w)
            else:
                z=r[t]&((1<<(8*w))-1);writes.append((p,w,z))
                for i in range(w):mem[p+i]=z>>(8*i)&255
        elif op in ('beqz','bnez','bne'):
            b=0 if len(x)==2 else value(x[1]);take=r[t]==b if op=='beqz' else r[t]!=b
            if take:pc=value(x[-1])
        elif op in ('j','ret','jal','jalr'):
            dest=r['ra'] if op=='ret' else addr(t) if op=='jalr' else value(x[-1])
            if op in ('jal','jalr'):r['ra']=pc
            pc=dest&~1
        elif op!='fence.i':
            a=value(x[1]);b=value(x[2]) if len(x)>2 else 0
            if op in ('li','mv','add','addi'):z=a+b
            elif op in ('auipc','lui'):z=(a<<12)+(at if op=='auipc' else 0)
            elif op=='mul':z=a*b
            else:raise ValueError((hex(at),op))
            r[t]=z&0xffffffff
    else:raise ValueError('step limit')
    expect=[(0x20003318,4,ptr),(io,4,0)]+[(ptr+i,1,0) for i in range(60)]+[(io,4,sample)]
    if (writes!=expect or reads!=[(0x4efdc,0x200033b4,1),(0x200003a0,io,4)] or
        fill!=[(ptr,0,60,0x4dbc2)] or r['s0']!=ptr or word(0x20003318,4)!=ptr):raise ValueError('third fill footprint')
