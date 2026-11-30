import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP=0x20004000; DONE=0xdead; SP=0x30000000; PROV=0x40000
Q=0x8440; P80=PROV+80; P80FN=0x40050
GP365=GP+365
PADDR={P80:P80FN}; STOPS={Q,P80FN,DONE}
def drive(gp365, qret):
    mem=dict(PADDR); mem[GP365]=gp365
    for i in range(4): mem[SP+12+i]=(DONE>>(8*i))&0xff
    ev=[]
    pc,regs=0x17320,{"sp":SP,"gp":GP,"ra":DONE}
    while True:
        pc,r,_=run(pc,regs,mem,stops=STOPS,limit=200)
        if pc==DONE: return ev+[("ret",)]
        if pc==Q: ev.append(("q",)); regs=dict(r,a0=qret); pc=r["ra"]
        elif pc==P80FN: ev.append(("p80",r["a0"],r["a1"])); return ev
random.seed(0x17320&0xffff); n=0
for _ in range(20000):
    gp365=random.randrange(256); qret=0 if random.random()<0.5 else random.randrange(1,1<<32)
    ev=drive(gp365,qret)
    if qret!=0: assert ev==[("q",),("p80",gp365,1)],ev
    else: assert ev==[("q",),("ret",)],ev
    n+=1
res={"cases":n,"logic":"q8440 ? prov80(gp365,1) : ret"}
(here/"verification.json").write_text(json.dumps(res,indent=1)+chr(10)); print(res)
