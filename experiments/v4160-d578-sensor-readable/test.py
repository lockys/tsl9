import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; FILL = 0x4c000
CALL = {0xfda6: "fda6", 0xfda0: "fda0", 0x10402: "metric", 0xd53c: "report", 0x167a6: "event", 0x9124: "timer", 0x90b0: "cancel", FILL: "fill"}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def drive(pc, regs, mem, A):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=2000)
        if pc == DONE:
            return evs, r
        nm = CALL[pc]
        a = [r[x] for x in ("a0", "a1", "a2", "a3")]
        ret = 0
        if nm in ("fda0", "metric"):
            evs.append(nm)
            ret = A[nm]
        elif nm in ("fda6", "event", "cancel"):
            evs.append((nm, a[0]))
        elif nm == "timer":
            evs.append((nm, a[0], a[1], a[2], a[3]))
        elif nm == "fill":
            evs.append((nm, a[0], a[1], a[2]))
        else:
            evs.append(nm)
        regs = dict(r, a0=ret)
        pc = r["ra"]


def model(A, cfg9, cur, latch, v, s0, exp):
    if cur != v:
        cur = v
        if (cfg9 & 192) == 64:
            exp.append(("fda6", v))
        exp.append("report")
    if latch:
        if not cur:
            latch = 0
            if (cfg9 & 192) == 128:
                exp.append(("fda6", 0))
    elif cur and s0:
        latch = 1
        if (cfg9 & 192) == 128:
            exp.append(("fda6", 1))
        exp.append("metric")
        if not A["metric"]:
            exp.append(("event", 160))
    exp.append("fda0")
    if A["fda0"] == 1:
        exp.append("metric")
        if A["metric"] <= 8:
            exp.append(("fda6", 0))
    return cur, latch


random.seed(49)
n = 0
kinds = set()
for _ in range(100000):
    cfgp = 0x20500000
    mem = {GP + 84: cfgp & 255, GP + 85: (cfgp >> 8) & 255, GP + 86: (cfgp >> 16) & 255, GP + 87: cfgp >> 24,
           0x40048: FILL & 255, 0x40049: (FILL >> 8) & 255, 0x4004a: 4}
    for i in range(16):
        mem[cfgp + i] = random.randrange(256)
    mem[cfgp + 9] = random.choice([0x40, 0x80, 0x00, 0xc0, random.randrange(256)])
    mem[GP + 237] = random.choice([0, 1])
    mem[GP + 240] = random.choice([0, 1])
    mem[GP + 241] = random.choice([0, 1])
    msg = 0x20700000
    f = [random.randrange(256) for _ in range(12)]
    for i, b in enumerate(f):
        mem[msg + i] = b
    kind = random.choice(["upd", "upd", "fa", "fb", "rep", "tim", "clr"])
    kinds.add(kind)
    entry = {"upd": 0xd578, "fa": 0xd632, "fb": 0xd64a, "rep": 0xd662, "tim": 0xd668, "clr": 0xd68a}[kind]
    A = {"fda0": random.choice([0, 1, 1]), "metric": random.choice([0, 3, 8, 9])}
    v = random.choice([0, 1]); s0 = random.choice([0, 1, 5]); on = random.choice([0, 1])
    m0 = dict(mem)
    cfg9 = g(m0, cfgp + 9)
    cur, latch, rep = g(m0, GP + 240), g(m0, GP + 237), g(m0, GP + 241)
    regs = {"a0": msg if kind in ("fa", "fb") else (on if kind == "tim" else v), "a1": s0, "sp": 0x30000000, "gp": GP, "ra": DONE}
    evs, r = drive(entry, regs, mem, A)
    exp = []
    if kind == "upd":
        cur, latch = model(A, cfg9, cur, latch, v, s0, exp)
    elif kind == "fa":
        cur, latch = model(A, cfg9, cur, latch, ((f[6] | (f[7] << 8)) >> 6) & 1, int(not (f[8] < 38)), exp)
    elif kind == "fb":
        cur, latch = model(A, cfg9, cur, latch, ((f[4] | (f[5] << 8)) >> 9) & 1, int(not (f[6] < 81)), exp)
    elif kind == "rep":
        assert r["a0"] == rep
    elif kind == "tim":
        exp = [("timer", 0xd50a, 0, 500, 0)] if on else [("cancel", 0xd50a)]
    else:
        exp = [("fill", GP + 240, 0, 2)]
    assert evs == exp, (kind, evs, exp)
    assert (g(mem, GP + 240), g(mem, GP + 237), g(mem, GP + 241)) == (cur, latch, rep), kind
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
