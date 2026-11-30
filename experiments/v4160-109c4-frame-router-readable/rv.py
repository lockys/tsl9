"""Tiny RV32 interpreter over the verified linear listing. Boundaries (call/jump targets in `stops`) end a run."""
import re, pathlib
M = 0xFFFFFFFF
_l = (pathlib.Path(__file__).resolve().parents[2]/"analysis/v4160-full-disassembly/linear.asm").read_text().splitlines()
CODE, SIZE = {}, {}
for _x in _l:
    m = re.search(r"0x([0-9a-f]{8})\s+([0-9a-f]+)\s+(.*)$", _x)
    if m: CODE[int(m[1],16)] = m[3].strip(); SIZE[int(m[1],16)] = len(m[2])//2
_rs=pathlib.Path(__file__).resolve().parent/"resync.asm"
if _rs.exists():
    for _x in _rs.read_text().splitlines():
        m = re.search(r"0x([0-9a-f]{8})\s+([0-9a-f]+)\s+(.*)$", _x)
        if m: CODE[int(m[1],16)] = m[3].strip(); SIZE[int(m[1],16)] = len(m[2])//2
def run(pc, r, mem, stops=(), limit=200, csr=None):
    r = {k: 0 for k in "zero ra sp gp tp t0 t1 t2 s0 s1 a0 a1 a2 a3 a4 a5 a6 a7 s2 s3 s4 s5 s6 s7 s8 s9 s10 s11 t3 t4 t5 t6".split()} | dict(r)
    def rd(a, n): return sum(mem.get((a+i)&M,0)<<(8*i) for i in range(n))
    def wr(a, n, v):
        for i in range(n): mem[(a+i)&M] = (v>>(8*i))&0xff
    def ea(s):
        mm = re.match(r"(-?\w+)\((\w+)\)", s); return (int(mm[1],0)+r[mm[2]])&M
    trace = []
    for _ in range(limit):
        if pc in stops: return pc, r, trace
        t = CODE[pc]; op, _, rest = t.partition(" "); a = [x.strip() for x in rest.split(",")] if rest else []
        nxt = pc + SIZE[pc]; v = lambda x: r[x]
        if op=="lbu": r[a[0]]=rd(ea(a[1]),1)
        elif op=="lhu": r[a[0]]=rd(ea(a[1]),2)
        elif op=="lb": v=rd(ea(a[1]),1); r[a[0]]=(v|0xFFFFFF00) if v&0x80 else v
        elif op=="lh": v=rd(ea(a[1]),2); r[a[0]]=(v|0xFFFF0000) if v&0x8000 else v
        elif op=="lw": r[a[0]]=rd(ea(a[1]),4)
        elif op=="sh": wr(ea(a[1]),2,r[a[0]])
        elif op=="sb": wr(ea(a[1]),1,r[a[0]]); trace.append(("sb",ea(a[1]),r[a[0]]&0xff))
        elif op=="sw": wr(ea(a[1]),4,r[a[0]])
        elif op=="lui": r[a[0]]=(int(a[1],0)<<12)&M
        elif op=="auipc": r[a[0]]=(pc+(int(a[1],0)<<12))&M
        elif op=="addi": r[a[0]]=(r[a[1]]+int(a[2],0))&M
        elif op=="li": r[a[0]]=int(a[1],0)&M
        elif op=="mv": r[a[0]]=r[a[1]]
        elif op=="add": r[a[0]]=(r[a[1]]+r[a[2]])&M
        elif op=="mul": r[a[0]]=(r[a[1]]*r[a[2]])&M
        elif op in("srli","c.srli"): r[a[0]]=r[a[1]]>>int(a[2],0)
        elif op=="slli": r[a[0]]=(r[a[1]]<<int(a[2],0))&M
        elif op=="ori": r[a[0]]=r[a[1]]|(int(a[2],0)&M)
        elif op=="andi": r[a[0]]=r[a[1]]&(int(a[2],0)&M)
        elif op=="xori": r[a[0]]=r[a[1]]^(int(a[2],0)&M)
        elif op=="and": r[a[0]]=r[a[1]]&r[a[2]]
        elif op=="or": r[a[0]]=r[a[1]]|r[a[2]]
        elif op=="sltu": r[a[0]]=int(r[a[1]]<r[a[2]])
        elif op=="sltiu": r[a[0]]=int(r[a[1]]<(int(a[2],0)&M))
        elif op=="bltu":
            if r[a[0]]<r[a[1]]: nxt=int(a[2],0)
        elif op=="blt":
            if (r[a[0]]^0x80000000)<(r[a[1]]^0x80000000): nxt=int(a[2],0)
        elif op=="bltz":
            if r[a[0]]>=0x80000000: nxt=int(a[1],0)
        elif op=="bgez":
            if r[a[0]]<0x80000000: nxt=int(a[1],0)
        elif op=="blez":
            if r[a[0]]==0 or r[a[0]]>=0x80000000: nxt=int(a[1],0)
        elif op=="srai": v=r[a[1]]; r[a[0]]=((v-(1<<32) if v&0x80000000 else v)>>int(a[2],0))&M
        elif op=="xor": r[a[0]]=r[a[1]]^r[a[2]]
        elif op=="sll": r[a[0]]=(r[a[1]]<<(r[a[2]]&31))&M
        elif op=="sra": v=r[a[1]]; r[a[0]]=((v-(1<<32) if v&0x80000000 else v)>>(r[a[2]]&31))&M
        elif op=="div":
            sg=lambda v: v-(1<<32) if v&0x80000000 else v
            x,y=sg(r[a[1]]),sg(r[a[2]])
            r[a[0]]=M if y==0 else (0x80000000 if (x==-(1<<31) and y==-1) else (abs(x)//abs(y)*(1 if (x<0)==(y<0) else -1))&M)
        elif op=="rem":
            sg=lambda v: v-(1<<32) if v&0x80000000 else v
            x,y=sg(r[a[1]]),sg(r[a[2]])
            r[a[0]]=(x&M) if y==0 else ((abs(x)%abs(y))*(1 if x>=0 else -1))&M
        elif op=="divu": r[a[0]]=(r[a[1]]//r[a[2]]) if r[a[2]] else M
        elif op=="srl": r[a[0]]=r[a[1]]>>(r[a[2]]&31)
        elif op=="neg": r[a[0]]=(-r[a[1]])&M
        elif op=="not": r[a[0]]=(~r[a[1]])&M
        elif op=="snez": r[a[0]]=int(r[a[1]]!=0)
        elif op=="seqz": r[a[0]]=int(r[a[1]]==0)
        elif op=="ble":
            if (r[a[0]]^0x80000000)<=(r[a[1]]^0x80000000): nxt=int(a[2],0)
        elif op=="bleu":
            if r[a[0]]<=r[a[1]]: nxt=int(a[2],0)
        elif op=="beq":
            if r[a[0]]==r[a[1]]: nxt=int(a[2],0)
        elif op=="bne":
            if r[a[0]]!=r[a[1]]: nxt=int(a[2],0)
        elif op=="bnez":
            if r[a[0]]!=0: nxt=int(a[1],0)
        elif op=="beqz":
            if r[a[0]]==0: nxt=int(a[1],0)
        elif op=="csrs": csr[a[0]] = csr.get(a[0],0) | r[a[1]]
        elif op=="csrc": csr[a[0]] = csr.get(a[0],0) & ~r[a[1]] & M
        elif op=="csrw": csr[a[0]] = r[a[1]]
        elif op=="mret": return "mret", r, trace
        elif op=="sub": r[a[0]]=(r[a[1]]-r[a[2]])&M
        elif op=="jr": nxt=(ea(a[0]) if "(" in a[0] else r[a[0]])&~1
        elif op=="jalr": t=(ea(a[0]) if "(" in a[0] else r[a[0]])&~1; r["ra"]=nxt; nxt=t
        elif op=="jal": r["ra"]=nxt; nxt=int(a[-1],0)
        elif op=="ret": nxt=r["ra"]
        elif op=="j": nxt=int(a[0],0)
        else: raise SystemExit("unsupported "+t)
        r["zero"]=0; pc=nxt
    raise SystemExit("limit")
