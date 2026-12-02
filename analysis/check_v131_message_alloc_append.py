"""Same-state 32-byte wrapper -> queue, V1.31 reference only. CLI: carrier rasm2.
Inner heap return is injected; byte copy is modeled, not hardware. The Xwchc
subword stores are conditional. Queue, stack, source and block are disjoint.
"""
from check_v131_id7_queue_append import decode, check
from pathlib import Path
import hashlib,sys


def run(code,P,old,pattern,*,inherited=None,heap=None,post=None):
    S=0x22000100;Q=0x20003198;IO=0x4002420c;M=(P or 0)+8
    from collections import ChainMap
    mem={} if inherited is None else ChainMap({},inherited);r=dict(sp=S,ra=0x4dffe,a0=7,a1=33,a2=0,a3=1,a4=2,a5=S+8,s0=8,s1=9,s2=10,zero=0)
    def put(p,w,v):mem.update({p+i:v>>(8*i)&255 for i in range(w)})
    def get(p,w):return sum(mem[p+i]<<(8*i) for i in range(w))
    def addr(x):d,b=x[:-1].split('(');return (r[b]+int(d))&0xffffffff
    if P:
        for i in range(40):put(P+i,1,pattern)
    if inherited is None:
        put(Q,4,old);put(IO,4,0x123);put(0x2000319d,1,8)
    else:
        check(P is None and heap is not None and get(0x2000319d,1)==8 and get(0x2000332e,1)==7)
        r['a0']=get(0x2000332e,1)
        # Explicit queue fixture, not an observation about the inherited head.
        put(Q,4,old)
    if old:put(old-8,4,0)
    for i in range(24):put(S+8+i,1,17+i)
    pc=0x4e2ee;header=[];requests=[];gates=[]
    for _ in range(220):
        if pc in (0x4354a,0x4dffe):break
        if pc==0x20000040:
            requests.append((r['a0'],r['a1']))
            if heap is not None:
                P=heap(code,r,mem,return_pc=0x20000270);M=P+8
                check(P and 0x2000418c<=P<=0x2000b18c-40 and get(P-2,2)==0xf020)
                pattern=mem.get(P+7)
            else:r['a0']=P
            pc=r['ra'];continue
        if pc==0x20000332:
            check((r['a0'],r['a1'],r['a2'])==(M+8,S+8,24))
            for i in range(24):put(M+8+i,1,get(S+8+i,1))
            pc=r['ra'];continue
        if pc==0x4325a:gates.append((get(M-8,4),get(M-2,1)))
        at=pc;w,o,x=code[pc];pc+=w;t=x[0]
        if o in ('sw','sh','sb'):
            p=addr(x[1]);z={'sw':4,'sh':2,'sb':1}[o];put(p,z,r[t]);
            if 0x20000274<=at<=0x2000027a:header.append((p,z,get(p,z)))
        elif o in ('lw','lbu'):r[t]=get(addr(x[1]),4 if o=='lw' else 1)
        elif o in ('li','addi','mv','lui','auipc','slli','srli','or'):
            a=r[x[1]] if x[1] in r else int(x[1],0);b=(r[x[2]] if x[2] in r else int(x[2],0)) if len(x)>2 else 0
            z=(a<<12)+(at if o=='auipc' else 0) if o in ('lui','auipc') else a<<b if o=='slli' else a>>b if o=='srli' else a|b if o=='or' else a+b;r[t]=z&0xffffffff
        elif o=='jalr':p=addr(t);r['ra']=pc;pc=p&~1
        elif o=='ret':pc=r['ra']&~1
        elif o in ('j','jal'):
            if o=='jal':r['ra']=pc
            pc=int(x[-1],0)
        elif o in ('beqz','bnez','beq','bleu','bltu'):
            a=r[t];b=r[x[1]] if len(x)==3 else 0
            if {'beqz':a==0,'bnez':a!=0,'beq':a==b,'bleu':a<=b,'bltu':a<b}[o]:pc=int(x[-1],0)
        elif o!='fence.i':raise ValueError((at,o))
    check(requests==[(40,0xf020)])
    if P:
        check(header==[(P,4,0),(P+4,2,32),(P+6,1,255)] and gates==[(0,255)])
        check(pc==0x4354a and (r['a0'],r['a1'])==(7,0x8000) and get(P+6,1)==7 and mem.get(P+7)==pattern)
        check(get(Q,4)==(old or M) and (not old or get(old-8,4)==M))
        if post is not None:post(code,r,mem)
    else:check(not header and not gates and pc==0x4dffe and r['a0']==0 and get(Q,4)==old)

    return P

def windows(img,tool):
    check(hashlib.sha256(img).hexdigest()=='133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22');code={}
    for p,off,n in [(0x4e2ee,0xe2ee,0x74),(0x43208,0x3208,0x8a),(0x2000021c,0x48c,0x70)]:code.update(decode(img,tool,p,off,n))
    for p,off in [(0x20000236,0x4a6),(0x4e2ee,0xe2ee)]:
        for at in range(p,p+(0x56 if p==0x20000236 else 0x74),2):
            if at not in code or code[at][1]!='fsd':continue
            w=int.from_bytes(img[off+at-p:off+at-p+2],'little');q=w&3;check(w>>13==5 and q in (0,2));regs='s0 s1 a0 a1 a2 a3 a4 a5'.split();d=8*((w>>10)&(7 if q==2 else 3))+2*(w>>5&3)+(0 if q==2 else w>>12&1)
            code[at]=(2,'sh' if q==2 else 'sb',[regs[w>>2&7],f'{d}({regs[w>>7&7]})'])
    code.update(decode(img,tool,0x4354a,0x354a,0x40))
    for at,raw,op,regs in [(0x43574,'1a21','lhu',['a4','0(a0)']),(0x43578,'0ea1','sh',['a1','0(a0)'])]:
        check(img[at-0x40000:at-0x40000+2]==bytes.fromhex(raw));code[at]=(2,op,regs)
    return code

if __name__=='__main__':
    code=windows(Path(sys.argv[1]).read_bytes(),sys.argv[2]);
    for P in (0,0x21000000,0x21000200):
        for old in (0,0x21001000):
            for pattern in (0x36,0xcc):run(code,P,old,pattern)
    print('PASS: 8 allocator-to-append paths, 4 null returns; size 40/tag f020, header (0,32,ff), ID 7')
