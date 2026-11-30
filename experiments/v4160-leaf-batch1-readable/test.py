"""Run the original instructions (parsed from the verified linear listing) against a Python port of leaves.c."""
import re, random, pathlib, json
M = 0xFFFFFFFF
here = pathlib.Path(__file__).resolve().parent
lst = (here/"../../analysis/v4160-full-disassembly/linear.asm").read_text().splitlines()
pat = re.compile(r"0x([0-9a-f]{8})\s+[0-9a-f]+\s+(.*)$")
code = {}
for l in lst:
    m = pat.search(l)
    if m: code[int(m[1],16)] = m[2].strip()
REG = "zero ra sp gp tp t0 t1 t2 s0 s1 a0 a1 a2 a3 a4 a5 a6 a7 s2 s3 s4 s5 s6 s7 s8 s9 s10 s11 t3 t4 t5 t6".split()
REG = ["zero","ra","sp","gp","tp","t0","t1","t2","s0","s1","a0","a1","a2","a3","a4","a5","a6","a7","s2","s3","s4","s5","s6","s7","s8","s9","s10","s11","t3","t4","t5","t6"]
def run(pc, regs, mem, stub=None):
    r = dict(regs); r["ra"] = 0xDEAD0000
    def rd(a, n): return sum(mem.get((a+i)&M,0)<<(8*i) for i in range(n))
    def wr(a, n, v):
        for i in range(n): mem[(a+i)&M]=(v>>(8*i))&0xff
    for _ in range(100):
        if pc == 0xDEAD0000: return r
        t = code[pc]; op, _, rest = t.partition(" "); a = [x.strip() for x in rest.split(",")] if rest else []
        r["zero"]=0; nxt = pc + (2 if False else 0)
        sz = SIZE[pc]; nxt = pc+sz
        def ld(n, sg=False):
            mm = re.match(r"(-?\w+)\((\w+)\)", a[1]); return rd((int(mm[1],0)+r[mm[2]])&M, n)
        if op=="lbu": r[a[0]]=ld(1)
        elif op=="lw": r[a[0]]=ld(4)
        elif op in("sb","sw"):
            mm=re.match(r"(-?\w+)\((\w+)\)",a[1]); wr((int(mm[1],0)+r[mm[2]])&M,1 if op=="sb" else 4,r[a[0]])
        elif op=="lui": r[a[0]]=(int(a[1],0)<<12)&M
        elif op=="auipc": r[a[0]]=(pc+(int(a[1],0)<<12))&M
        elif op=="addi": r[a[0]]=(r[a[1]]+int(a[2],0))&M
        elif op=="li": r[a[0]]=int(a[1],0)&M
        elif op=="mv": r[a[0]]=r[a[1]]
        elif op=="add": r[a[0]]=(r[a[1]]+r[a[2]])&M
        elif op=="mul": r[a[0]]=(r[a[1]]*r[a[2]])&M
        elif op=="srli": r[a[0]]=r[a[1]]>>int(a[2],0)
        elif op=="andi": r[a[0]]=r[a[1]]&(int(a[2],0)&M)
        elif op=="sltiu": r[a[0]]=int(r[a[1]]<(int(a[2],0)&M))
        elif op=="bltu":
            if r[a[0]]<r[a[1]]: nxt=int(a[2],0)
        elif op=="bnez":
            if r[a[0]]!=0: nxt=int(a[1],0)
        elif op=="jalr":
            r["ra"]=nxt; nxt=stub(r)
        elif op=="jal":
            r["ra"]=nxt; nxt=int(a[-1],0)  # r2 prints rd=ra jal as "jal target"
        elif op=="ret": nxt=r["ra"]
        elif op=="j": nxt=int(a[0],0)
        elif op in("sw",): pass
        else: raise SystemExit("unsupported "+t)
        if op=="jal" and len(a)==1: pass
        pc = nxt
    raise SystemExit("no return")
# instruction sizes from listing bytes
SIZE={}
for l in lst:
    m=re.search(r"0x([0-9a-f]{8})\s+([0-9a-f]+)\s",l)
    if m: SIZE[int(m[1],16)]=len(m[2])//2
def C(op_ret): return op_ret
random.seed(1); n=0
def leaf_81aa(g): return g
def f_81b0(v): return ((v*10)&M)>>4
def f_81ca(v): return ((((v*10)&M)>>4)*1000)&M
for _ in range(3000):
    gp=random.randrange(0x20000000,0x20010000)&~3; mem={}
    # 81aa
    mem[gp+167]=random.randrange(256); r=run(0x81aa,{"gp":gp},mem)
    assert r["a0"]==mem[gp+167]; n+=1
    # 81b0/81ca: provider at *(0x4007c) returns v via stub
    v=random.getrandbits(32); mem2={0x4007c+i:(0x9000>>(8*i))&0xff for i in range(4)}
    stub=lambda r,v=v:(r.__setitem__("a0",v) or r["ra"])
    assert run(0x81b0,{"sp":0x30000000,"gp":gp},mem2,stub)["a0"]==f_81b0(v); n+=1
    stub2=lambda r,v=v:(r.__setitem__("a0",v) or r["ra"])
    # 81ca calls 81b0 via jal; the inner jalr hits stub2
    assert run(0x81ca,{"sp":0x30000000,"gp":gp},mem2,stub2)["a0"]==f_81ca(v); n+=1
    # cfg-based
    cfg=random.randrange(0x20020000,0x20030000); mem={}
    for i in range(8): mem[cfg+i]=random.randrange(256)
    for i in range(4): mem[gp+84+i]=(cfg>>(8*i))&0xff
    for i in range(3): mem[gp+193+i]=random.randrange(256)
    assert run(0x81de,{"gp":gp},dict(mem))["a0"]==(mem[cfg+5]&3)+1; n+=1
    idx=random.randrange(0,6)
    m=dict(mem); r=run(0x820c,{"gp":gp,"a0":idx},m)
    for i in range(3): assert m[gp+193+i]==(0 if (idx<=2 and i==idx) else mem[gp+193+i])
    exp=0 if (mem[cfg+4]&8 or idx>2) else int(mem[gp+193+idx]<3)
    assert run(0x821e,{"gp":gp,"a0":idx},dict(mem))["a0"]==exp; n+=1
    # auipc leaves: byte at pc+0x20004000+disp
    for pc,disp in((0x81ee,-793),(0x81f8,-782),(0x8202,-801)):
        addr=(pc+0x20004000+disp)&M; mm={addr:random.randrange(256)}
        assert run(pc,{}, mm)["a0"]==mm[addr]; n+=1
res={"comparisons":n,"leaves":["81aa","81b0","81ca","81de","81ee","81f8","8202","820c","821e"]}
(here/"verification.json").write_text(json.dumps(res,indent=1)+"\n"); print(res)
