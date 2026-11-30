import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP=0x20004000; DONE=0xdead; SP=0x30000000
PRE=0x1919c; POST=0x191ae
HI=0x40002808; LO=0x4000280c
STOPS={PRE,POST,DONE}
def rdh(mem,a): return mem.get(a,0)|(mem.get(a+1,0)<<8)
def drive(val):
    mem={}
    for i in range(4): mem[SP+28+i]=(DONE>>(8*i))&0xff
    ev=[]
    pc,regs=0x19248,{"sp":SP,"gp":GP,"ra":DONE,"a0":val}
    while True:
        pc,r,_=run(pc,regs,mem,stops=STOPS,limit=200)
        if pc==DONE: return ev+[("ret",)],mem
        if pc==PRE: ev.append(("pre",)); regs=dict(r,a0=0); pc=r["ra"]
        elif pc==POST: ev.append(("post",)); return ev,mem
random.seed(0x19248&0xffff); n=0
for _ in range(20000):
    val=random.randrange(1<<32)
    ev,mem=drive(val)
    assert ev==[("pre",),("post",)],ev
    assert rdh(mem,HI)==((val>>16)&15)
    assert rdh(mem,LO)==(val&0xffff)
    n+=1
res={"cases":n,"reg_hi":"0x40002808=(val>>16)&15","reg_lo":"0x4000280C=val&0xFFFF"}
(here/"verification.json").write_text(json.dumps(res,indent=1)+chr(10)); print(res)
