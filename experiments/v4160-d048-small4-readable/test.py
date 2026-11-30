import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; REC = 0x2000bf38; M44 = 0x2000bf44; FILL = 0x4c000
CALL = {0x10402: "metric", 0x10022: "r10022", FILL: "fill", 0x13c4e: "changed"}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def drive(pc, regs, mem, metric):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=1000)
        if pc == DONE:
            return evs, r
        nm = CALL[pc]
        a = [r[x] for x in ("a0", "a1", "a2")]
        ret = 0
        if nm == "metric":
            evs.append(nm)
            ret = metric
        elif nm == "r10022":
            evs.append((nm, a[0], a[1]))
        elif nm == "fill":
            evs.append((nm, a[0], a[1], a[2]))
        else:
            evs.append(nm)
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(45)
n = 0
kinds = set()
for _ in range(80000):
    mem = {0x40048: FILL & 255, 0x40049: (FILL >> 8) & 255, 0x4004a: 4}
    for k in range(20):
        mem[REC + k] = random.choice([0, 1, 2, 4, random.randrange(256)])
    for k in range(4):
        mem[GP + 232 + k] = random.choice([0, 1, 2, random.randrange(256)])
    mem[GP + 354] = random.choice([0, 1])
    msg = 0x20700000
    f = [random.randrange(256) for _ in range(12)]
    if random.random() < .4:
        for k in range(4):
            mem[GP + 232 + k] = f[3 + k]
    for i, b in enumerate(f):
        mem[msg + i] = b
    kind = random.choice(["m45", "m44", "set", "req", "clr", "ta", "tb", "at", "tc", "ab"])
    kinds.add(kind)
    entry = {"m45": 0xd048, "m44": 0xd052, "set": 0xd05c, "req": 0xd07c, "clr": 0xd0ee, "ta": 0xd104, "tb": 0xd14a, "at": 0xd190, "tc": 0xd196, "ab": 0xd1a8}[kind]
    a0 = random.choice([0, 1, 2, 4, 9, random.randrange(256)]) if kind in ("set", "req") else msg
    a1, a2 = random.randrange(256), random.randrange(256)
    metric = random.choice([0, 8, 9, 50])
    if kind == "tb":
        for k, idx in enumerate((3, 5, 7, 9)):
            if random.random() < .5:
                mem[GP + 232 + k] = f[idx]
    m0 = dict(mem)
    w = [g(m0, REC + k) for k in range(20)]
    t = [g(m0, GP + 232 + k) for k in range(4)]
    evs, r = drive(entry, {"a0": a0, "a1": a1, "a2": a2, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem, metric)
    exp = []
    if kind == "m45":
        assert r["a0"] == w[13]
    elif kind == "m44":
        assert r["a0"] == w[12]
    elif kind == "set":
        w[0], w[1], w[2], w[3] = 1, a0 & 255, (-a2) & 255, a1 & 255
    elif kind == "req":
        x = a0
        if w[12] != (x & 255):
            exp.append("metric")
            if metric <= 8:
                if g(m0, GP + 354):
                    exp.append(("r10022", x, 0))
                else:
                    word = {2: 0x01000201, 4: 0x01000401, 1: 0x01000501}.get(x)
                    if word is not None:
                        for k in range(4):
                            w[k] = (word >> (8 * k)) & 255
    elif kind == "clr":
        exp = [("fill", REC, 0, 16)]
    elif kind in ("ta", "tb"):
        vals = [f[3], f[4], f[5], f[6]] if kind == "ta" else [f[3], f[5], f[7], f[9]]
        if t != vals:
            t = vals
            exp = ["changed"]
    elif kind == "at":
        assert r["a0"] == GP + 232
    elif kind == "tc":
        exp = [("fill", GP + 232, 0, 4)]
    else:
        assert r["a0"] == 0x2000bf48
    assert evs == exp, (kind, evs, exp)
    assert [g(mem, REC + k) for k in range(20)] == w and [g(mem, GP + 232 + k) for k in range(4)] == t, kind
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
