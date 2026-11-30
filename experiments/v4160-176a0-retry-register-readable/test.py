import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP=0x20004000; DONE=0xdead; SP=0x30000000
ATT=0x1753a; SCHED=0x9124; SELF=0x176a0; CB=0x17666
C377=GP+377
STOPS={ATT,SCHED,DONE}
def drive(cnt, att_ret):
    mem={C377:cnt}
    for i in range(4): mem[SP+28+i]=(DONE>>(8*i))&0xff
    ev=[]
    pc,regs=0x176a0,{"sp":SP,"gp":GP,"ra":DONE}
    while True:
        pc,r,_=run(pc,regs,mem,stops=STOPS,limit=300)
        if pc==DONE: return ev+[("ret",)], mem
        if pc==ATT:
            hw=mem.get(r["a3"],0)|(mem.get(r["a3"]+1,0)<<8)
            ev.append(("att",r["a0"],r["a1"],r["a2"],hw,r["a4"],r["a5"])); regs=dict(r,a0=att_ret); pc=r["ra"]
        elif pc==SCHED:
            ev.append(("sched",r["a0"],r["a1"],r["a2"],r["a3"])); return ev, mem
random.seed(0x176a0&0xffff); n=0
for _ in range(20000):
    cnt=random.randrange(256); att=0 if random.random()<0.5 else random.randrange(1,1<<32)
    ev,mem=drive(cnt,att)
    att_ev=("att",0xb562,21,15,0x62b5,2,CB)
    if att!=0:
        assert ev==[att_ev,("ret",)],ev
    else:
        nc=(cnt+1)&0xff
        assert mem[C377]==nc
        if nc>4: assert ev==[att_ev,("ret",)],ev
        else: assert ev==[att_ev,("sched",SELF,0,500,0)],ev
    n+=1
res={"cases":n,"attempt":"0x1753A(0xB562,21,15,&0x62B5,2,0x17666)","retry":"gp[377]<=4 -> resched 500"}
(here/"verification.json").write_text(json.dumps(res,indent=1)+chr(10)); print(res)
