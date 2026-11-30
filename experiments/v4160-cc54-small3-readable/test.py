import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; P = 0x2000bf24; B8202 = 0x2000bee1
CALL = {0xc7aa: "flag", 0x9792: "r9792", 0x13d48: "notify", 0xf688: "f688"}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=1000)
        if pc == DONE:
            return evs, r
        nm = CALL[pc]
        a = [r[x] for x in ("a0", "a1")]
        evs.append((nm, a[0], a[1]) if nm == "f688" else (nm, a[0]))
        regs = dict(r, a0=0)
        pc = r["ra"]


random.seed(43)
n = 0
kinds = set()
for _ in range(60000):
    cfgp = 0x20500000
    mem = {GP + 84: cfgp & 255, GP + 85: (cfgp >> 8) & 255, GP + 86: (cfgp >> 16) & 255, GP + 87: cfgp >> 24}
    for i in range(16):
        mem[cfgp + i] = random.randrange(256)
    mem[cfgp + 7] = random.choice([0x10, 0x00, 0x30, 0x20, random.randrange(256)])
    mem[B8202] = random.choice([0, 1, 1])
    mem[GP + 357] = random.randrange(0, 8)
    for k in range(10):
        mem[P + k] = random.choice([0, 0, 1, 2, random.randrange(256)])
    kind = random.choice(["p0", "p2", "sp1", "gp1", "reset", "maybe", "tog", "gp2", "gp3", "s78"])
    kinds.add(kind)
    entry = {"p0": 0xcc54, "p2": 0xcc60, "sp1": 0xcc78, "gp1": 0xcc82, "reset": 0xcc8c, "maybe": 0xccc2, "tog": 0xccf6, "gp2": 0xcd44, "gp3": 0xcd4e, "s78": 0xcd58}[kind]
    a0 = random.choice([0, 1, 5, 200])
    a1 = random.choice([0, 1, 7])
    m0 = dict(mem)
    p = [g(m0, P + k) for k in range(10)]
    evs, r = drive(entry, {"a0": a0, "a1": a1, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem)
    exp = []
    cfg7, kv, en = g(m0, cfgp + 7), g(m0, GP + 357), g(m0, B8202)

    def reset_all(v, refresh):
        p[5] = 0
        exp.append(("flag", v))
        if not v:
            p[1] = 0
        if refresh:
            exp.append(("r9792", v))
        exp.append(("notify", 0))

    def maybe():
        if p[2]:
            reset_all(0, 0)
            exp.append(("f688", 0, 0))
        elif p[1]:
            p[1] = 0

    if kind == "p0":
        p[0] = 1
    elif kind == "p2":
        p[2] = 1
        p[4], p[5] = 768 & 255, 768 >> 8
    elif kind == "sp1":
        p[1] = a0
    elif kind == "gp1":
        assert r["a0"] == p[1]
    elif kind == "reset":
        reset_all(a0, a1)
    elif kind == "maybe":
        maybe()
    elif kind == "tog":
        if not en:
            maybe()
        elif (cfg7 & 48) == 16 and ((kv - 1) & 255) <= 3:
            p[1] ^= 1
    elif kind == "gp2":
        assert r["a0"] == p[2]
    elif kind == "gp3":
        assert r["a0"] == p[3]
    else:
        p[7], p[8] = a0, a1
    assert evs == exp, (kind, evs, exp)
    assert [g(mem, P + k) for k in range(10)] == p, kind
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
