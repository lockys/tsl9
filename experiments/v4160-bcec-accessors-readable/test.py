import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; W = 0x2000befc; X = 0x2000bf0c
CALL = {0xd052: "probe", 0x171de: "r171de", 0xf058: "f058", 0x13d48: "notify"}
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def drive(pc, regs, mem, probe):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=500)
        if pc == DONE: return evs, r
        nm = CALL[pc]; ret = 0
        if nm == "probe": evs.append(nm); ret = probe
        elif nm == "notify": evs.append((nm, r["a0"]))
        else: evs.append(nm)
        regs = dict(r, a0=ret); pc = r["ra"]
random.seed(36); n = 0; kinds = set()
for _ in range(30000):
    mem = {W+k: random.randrange(256) for k in range(2)} | {X+k: random.randrange(256) for k in range(8)}
    kind = random.choice(["w0", "w1", "sw1", "chk", "x1", "ay1", "ay0", "sz1", "gz1", "sz0"]); kinds.add(kind)
    entry = {"w0": 0xbcec, "w1": 0xbcf6, "sw1": 0xbd00, "chk": 0xbd0a, "x1": 0xbd3a, "ay1": 0xbd46, "ay0": 0xbd50, "sz1": 0xbd5a, "gz1": 0xbd64, "sz0": 0xbd6e}[kind]
    v = random.choice([0, 2, 15, random.randrange(256), g(mem, W+1)]); probe = random.choice([2, 0, 1]); m0 = dict(mem)
    evs, r = drive(entry, {"a0": v, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem, probe); exp = []
    w = [g(m0, W+k) for k in range(2)]; x = [g(m0, X+k) for k in range(8)]
    if kind == "w0": assert r["a0"] == w[0]
    elif kind == "w1": assert r["a0"] == w[1]
    elif kind == "sw1": w[1] = v
    elif kind == "chk":
        if w[1] != v:
            exp.append("probe")
            if probe != 2: exp.append("r171de"); x[0] = 15
    elif kind == "x1": x[1] = 12
    elif kind == "ay1": assert r["a0"] == X+5
    elif kind == "ay0": assert r["a0"] == X+4
    elif kind == "sz1": x[7] = v
    elif kind == "gz1": assert r["a0"] == x[7]
    else: x[6] = v; exp = ["f058", ("notify", 0)]
    assert evs == exp, (kind, evs, exp)
    assert [g(mem, W+k) for k in range(2)] == w and [g(mem, X+k) for k in range(8)] == x, kind
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
