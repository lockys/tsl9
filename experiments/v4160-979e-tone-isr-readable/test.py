import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; S = 0x2000bebc; HW = 0x40000400; TICK = 0x81b0; FREE = 0x4c000; CB = 0x4c010
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
random.seed(18); n = 0; phases = set()
def snap(m): return {a: m.get(a, 0) for a in list(range(S, S+20)) + list(range(HW, HW+0x50)) + list(range(0x20600000, 0x20600080))}
for _ in range(10000):
    mem = {}; put(mem, 0x40068, FREE, 4)
    cfgp = 0x20500000; cfg2 = random.choice([0, 7, 150, 255]); put(mem, GP+84, cfgp, 4); mem[cfgp+2] = cfg2
    phase = random.choice([0, 1, 2, 3, 0, 1, 2, 4]); idx = random.randrange(0, 5)
    deadline = random.randrange(0, 1000); now = random.choice([deadline, deadline+3, max(0, deadline-1), random.randrange(0, 1000)])
    seqp = random.choice([0x20600000, 0x20600000, 0])
    put(mem, S, deadline, 4); mem[S+4] = random.choice([0, 1, 3]); mem[S+5] = phase; mem[S+6] = idx; put(mem, S+8, random.choice([0, 0, 25]), 2)
    put(mem, S+12, random.choice([0, CB]), 4); put(mem, S+16, seqp, 4)
    for e in range(8):
        for k in range(3): put(mem, 0x20600000+6*e+2*k, random.choice([0, 0, random.randrange(1, 4000), 435]), 2)
    status = random.choice([0, 1, 3, 0x10]); put(mem, HW+16, status, 2)
    for off in (0x24, 0x2c, 0x3c): put(mem, HW+off, random.getrandbits(16), 2)
    put(mem, HW, random.getrandbits(16), 2)
    m0 = dict(mem); regs = {"sp": 0x30000000, "gp": GP, "ra": 0xdead}; evs = []; pc = 0x979e
    while True:
        pc, r, _ = run(pc, regs, mem, stops={TICK, FREE, CB}, limit=2000)
        if pc == "mret": break
        if pc == TICK: evs.append("now"); regs = dict(r, a0=now); pc = r["ra"]; continue
        if pc == FREE: evs.append(("free", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]; continue
        evs.append(("cb", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
    # ---- model
    m = dict(m0); exp = []
    def stop(): put(m, HW+0x2c, 0xffff, 2); put(m, HW+0x3c, 0, 2); put(m, HW, g(m, HW, 2) & 0xfffe, 2)
    def ent(i): b = g(m, S+16, 4); return [g(m, b+6*i+2*k, 2) for k in range(3)]
    def tick(): exp.append("now"); return now
    if g(m, HW+16, 2) & 1:
        put(m, HW+16, g(m, HW+16, 2) & 0xfffe, 2)
        if tick() >= g(m, S, 4):
            ph = g(m, S+5)
            if ph == 0:
                e0 = ent(g(m, S+6)); f = e0[0]
                per = ((1000000 // f) - 1) & 0xffff if f else 0xfffe
                put(m, HW+0x2c, per, 2)
                duty = 200 if g(m, S+4) else g(m, g(m, GP+84, 4)+2)
                put(m, HW+0x3c, duty, 2)
                if g(m, HW+0x3c, 2) > 200: put(m, HW+0x3c, 200, 2)
                put(m, S, (tick() + e0[1]) & M, 4); put(m, S+5, (ph+1) & 255, 1)
            elif ph == 1:
                put(m, HW+0x3c, 0, 2); e1 = ent(g(m, S+6)); put(m, S, (tick() + e1[2]) & M, 4); put(m, S+5, ph+1, 1)
            elif ph == 2:
                i2 = (g(m, S+6)+1) & 255; put(m, S+6, i2, 1)
                if ent(i2)[0] != 0: put(m, S+5, 0, 1)
                else:
                    if g(m, S+16, 4): exp.append(("free", g(m, S+16, 4))); put(m, S+16, 0, 4)
                    if g(m, S+8, 2): put(m, S, (tick() + g(m, S+8, 2)) & M, 4); put(m, S+8, 0, 2); put(m, S+5, 3, 1)
                    else: stop()
            elif ph == 3:
                stop(); cbp = g(m, S+12, 4)
                if cbp: put(m, S+12, 0, 4); exp.append(("cb", 0))
                put(m, S+4, 0, 1)
            phases.add(ph)
    assert evs == exp, (phase, evs, exp)
    assert snap(mem) == snap(m), (phase, [hex(a) for a, v in snap(mem).items() if snap(m)[a] != v][:6])
    n += 1
res = {"cases": n, "phases": sorted(phases)}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
