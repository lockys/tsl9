"""Bounded V1.31 allocation/record initialization from inherited registers and RAM.

Requires the driver's decoded instruction map, successful synthetic memory accesses
and Xwchc decoding. Does not inject a return pointer or call the following helper.
"""


def replay(code, regs, mem, first, first_count, after_init=None):
    slot, count, io = 0x20002f98, 0x20002fa0, 0x4002420c
    r = regs.copy()
    def load(addr, size):
        return sum(mem[addr+i] << (8*i) for i in range(size))
    def value(name):
        return r[name] if name in r else int(name, 0)
    def addr(arg):
        off, base = arg[:-1].split('(')
        return (r[base] + int(off)) & 0xffffffff

    size = r['a0']; sample = load(io, 4)
    if (size not in (0,4080) or size != 16*load(count,1) or
            (r['a1'],r['ra']) != (0x4c05,0x4db60)):
        raise ValueError('second request')
    pc = 0x20000040; ptr = None; reads = []; writes = []
    for _ in range(25000):
        if pc == 0x4efd8: break
        if pc == 0x4db60:
            if ptr is not None: raise ValueError('repeated allocator return')
            ptr = r['a0']
            if bool(size) != bool(ptr): raise ValueError('unexpected inherited heap result')
            if ptr and (load(ptr-2,2) != 0x4c05 or load(ptr-4,2) < size or
                        not 0x2000418c <= ptr <= 0x2000b18c-size or
                        (ptr < first+first_count*16 and first < ptr+size)):
                raise ValueError('second allocation layout')
        at = pc; width,op,x = code[pc]; pc += width; t = x[0]
        if op in ('lw','lhu','lbu','sw','sh','sb'):
            p=addr(x[1]); w={'lw':4,'sw':4,'sh':2,'lhu':2,'lbu':1,'sb':1}[op]
            if op.startswith('l'):
                r[t]=load(p,w)
                if ptr is not None: reads.append((p,w))
            else:
                z=r[t]&((1<<(8*w))-1)
                if ptr is not None: writes.append((p,w,z))
                for i in range(w): mem[p+i]=(z>>(8*i))&255
        elif op in ('bne','bnez','beqz','bltu','bleu'):
            a=r[t]; b=0 if len(x)==2 else value(x[1])
            take={'bne':a!=b,'bnez':a!=b,'beqz':a==b,'bltu':a<b,'bleu':a<=b}[op]
            if take: pc=value(x[-1])
        elif op in ('j','ret','jal','jalr'):
            dest=r['ra'] if op=='ret' else addr(t) if op=='jalr' else value(x[-1])
            if op in ('jal','jalr'): r['ra']=pc
            pc=dest&~1
        elif op!='fence.i':
            a=value(x[1]); b=value(x[2]) if len(x)>2 else 0
            if op in ('li','addi','add'): z=a+b
            elif op=='sub': z=a-b
            elif op=='andi': z=a&b
            elif op=='slli': z=a<<(b&31)
            elif op=='srli': z=a>>(b&31)
            elif op in ('auipc','lui'): z=(a<<12)+(at if op=='auipc' else 0)
            else: raise ValueError((hex(at),op))
            r[t]=z&0xffffffff
    else: raise ValueError('step bound')
    expected=[(slot,4,ptr)]
    if ptr:
        expected += [(io,4,0)]+[(ptr+i,1,0) for i in range(size)]+[(io,4,sample)]
        expected += [(ptr+i+9,1,255) for i in range(0,size,16)]
    else: expected += [(count,1,0),(count+1,1,0)]
    if (ptr is None or writes != expected or r['ra'] != 0x4db88 or
        reads != ([(count,1),(io,4),(slot,4),(count,1)] if ptr else [])):
        raise ValueError('record initialization')
    if after_init is not None:
        after_init(code,r,mem,ptr)
    return ptr
