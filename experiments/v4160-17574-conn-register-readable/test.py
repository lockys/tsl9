import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP=0x20004000; DONE=0xdead; SP=0x30000000; PROV=0x40000
COPY=PROV+76; COPYFN=0xe04c
P512=PROV+512; P88=PROV+88; P80=PROV+80
P512FN,P88FN,P80FN=0x40200,0x40058,0x40050
ST=0x2000c7a0; SRCP=0x20050000
PADDR={COPY:COPYFN,P512:P512FN,P88:P88FN,P80:P80FN}
STOPS=set(PADDR.values())|{DONE}
def drive(p0,conn,length,src,extra,st0):
    mem=dict(PADDR); mem[ST]=st0
    for i,b in enumerate(src): mem[SRCP+i]=b
    for i in range(4): mem[SP+12+i]=(DONE>>(8*i))&0xff
    ev=[]
    pc,regs=0x17574,{"sp":SP,"gp":GP,"ra":DONE,"a0":p0,"a1":conn,"a2":length,"a3":SRCP,"a5":extra}
    while True:
        pc,r,_=run(pc,regs,mem,stops=STOPS,limit=400)
        if pc==DONE: return r["a0"],ev,mem
        if pc==COPYFN:
            for j in range(r["a2"]): mem[r["a0"]+j]=mem.get(r["a1"]+j,0)
            ev.append(("copy",r["a0"]-ST,r["a1"]-SRCP,r["a2"])); regs=dict(r,a0=r["a0"]); pc=r["ra"]
        elif pc==P512FN: ev.append(("p512",r["a0"])); regs=dict(r,a0=0); pc=r["ra"]
        elif pc==P88FN: ev.append(("p88",r["a0"],r["a1"],r["a2"])); regs=dict(r,a0=0); pc=r["ra"]
        elif pc==P80FN: ev.append(("p80",r["a0"],r["a1"])); regs=dict(r,a0=0); pc=r["ra"]
def rdw(mem,a): return sum(mem.get(a+i,0)<<(8*i) for i in range(4))
random.seed(0x17574&0xffff); n=0
for _ in range(10000):
    p0=random.randrange(1<<32); conn=random.randrange(1<<32)
    length=random.randrange(0,16); src=[random.randrange(256) for _ in range(16)]
    extra=random.randrange(1<<32); st0=random.randrange(256)
    ret,ev,mem=drive(p0,conn,length,src,extra,st0)
    assert ret==0
    assert mem[ST+8]==50 and mem[ST+9]==((length+3)&0xff)
    assert rdw(mem,ST+4)==extra
    assert [mem.get(ST+13+j,0) for j in range(length)]==src[:length]
    assert ev==[("copy",13,0,length),("p512",conn),("p88",st0,2,320),("p80",st0,1)],ev
    n+=1
res={"cases":n,"state":"0x2000C7A0","providers":[512,88,80]}
(here/"verification.json").write_text(json.dumps(res,indent=1)+chr(10)); print(res)
