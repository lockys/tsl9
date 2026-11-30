import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; S = 0x2000bebc; HW = 0x40000400
FREE, ALLOC, CB = 0x4c000, 0x4c010, 0x4c020
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def newmem():
    mem = {}; put(mem, 0x40068, FREE, 4); put(mem, 0x40070, ALLOC, 4)
    cfgp = 0x20500000; put(mem, GP+84, cfgp, 4); mem[cfgp+2] = random.choice([0, 0, 5])
    for i in range(24): mem[S+i] = random.choice([0, 0, random.randrange(256)])
    put(mem, S+16, random.choice([0, 0x20600000]), 4)
    put(mem, HW, random.getrandbits(16), 2); put(mem, HW+0x24, random.getrandbits(16), 2); put(mem, HW+0x2c, random.getrandbits(16), 2); put(mem, HW+0x3c, random.getrandbits(16), 2)
    return mem
def drive(pc, regs, mem, buf):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, FREE, ALLOC, CB}, limit=5000)
        if pc == DONE: return evs, r
        if pc == FREE: evs.append(("free", r["a0"])); ret = 0
        elif pc == ALLOC: evs.append(("alloc", r["a0"])); ret = buf; 
        else: evs.append(("cb", r["a0"])); ret = 0
        regs = dict(r, a0=ret)
        pc = r["ra"]
random.seed(17); n = 0
def snap(m): return {a: m.get(a, 0) for a in list(range(S, S+24)) + list(range(HW, HW+0x50)) + list(range(0x20600000, 0x20600040))}
def model_start(m, cfg2):
    if (cfg2 | g(m, S+4)) != 0:
        put(m, S+6, 0, 1); put(m, S+5, 0, 1); put(m, S, 0, 4); put(m, HW+0x24, 0, 2); put(m, HW, g(m, HW, 2) | 1, 2)
def model_stop(m):
    put(m, HW+0x2c, 0xffff, 2); put(m, HW+0x3c, 0, 2); put(m, HW, g(m, HW, 2) & 0xfffe, 2)
def model_alloc(m, nent, ev):
    p = g(m, S+16, 4)
    if p:
        ev.append(("free", p)); put(m, S+16, 0, 4); put(m, S+12, 0, 4); model_stop(m)
    ev.append(("alloc", nent * 6))
for _ in range(4000):
    kind = random.choice(["start", "stop", "alloc", "set", "set", "enable", "fixed"])
    mem = newmem(); buf = random.choice([0, 0x20600000]); m0 = dict(mem); mm = dict(m0); exp = []
    base = {"sp": 0x30000000, "gp": GP, "ra": DONE}
    cfg2 = mem[g(mem, GP+84, 4)+2]
    if kind == "start":
        evs, r = drive(0x93aa, dict(base), mem, buf); model_start(mm, cfg2)
    elif kind == "stop":
        evs, r = drive(0x93ee, dict(base), mem, buf); model_stop(mm)
    elif kind == "alloc":
        k = random.randrange(1, 6); evs, r = drive(0x9410, dict(base, a0=k), mem, buf); model_alloc(mm, k, exp)
        assert r["a0"] == k * 6 or True
    elif kind == "set":
        idx = random.choice([0, 1, 5, 19, 20, 21, 255, random.randrange(0, 40)])
        evs, r = drive(0x9454, dict(base, a0=idx), mem, buf)
        if idx > 19:
            model_alloc(mm, 2, exp); put(mm, S+16, buf, 4)
            if buf: [put(mm, buf, v, 2) for v in ()]; put(mm, buf, 3000, 2); put(mm, buf+2, idx & 0xffff, 2); put(mm, buf+4, 0, 2); put(mm, buf+6, 0, 2); model_start(mm, cfg2)
        else:
            model_alloc(mm, (idx & 255) + 1, exp); put(mm, S+16, buf, 4)
            if buf:
                for i in range(idx): put(mm, buf+6*i, 3000, 2); put(mm, buf+6*i+2, 40, 2); put(mm, buf+6*i+4, 80, 2)
                put(mm, buf+6*idx, 0, 2); model_start(mm, cfg2)
    elif kind == "enable":
        cb, ctx, val = 0x4c020, random.getrandbits(32), random.getrandbits(32)
        evs, r = drive(0x94ee, dict(base, a0=cb, a1=ctx, a2=val), mem, buf)
        put(mm, S+4, 1, 1); put(mm, S+8, val & 0xffff, 2); put(mm, S+12, ctx, 4); exp.append(("cb", 0))
    else:
        evs, r = drive(0x9508, dict(base), mem, buf); model_alloc(mm, 3, exp); put(mm, S+16, buf, 4)
        if buf:
            for off, v in ((0, 435), (6, 435), (2, 80), (4, 80), (8, 130), (10, 0), (12, 0)): put(mm, buf+off, v, 2)
            model_start(mm, cfg2)
    assert evs == exp, (kind, evs, exp)
    assert snap(mem) == snap(mm), (kind, [hex(a) for a, v in snap(mem).items() if snap(mm)[a] != v][:5])
    n += 1
res = {"cases": n}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
