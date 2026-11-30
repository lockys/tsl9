import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; U = 0x2000beec
CALL = {0x13d48: "notify", 0x81b0: "now", 0xf65c: "ga", 0xd3e8: "gb", 0xb254: "tcb", 0x12a08: "send", 0x9124: "timer", 0x9792: "r9792"}
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def rb(m, a, n): return [m.get(a+j, 0) for j in range(n)]
def drive(pc, regs, mem, ga, gb, now):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=2000)
        if pc == DONE: return evs, r
        nm = CALL[pc]; a = [r[x] for x in ("a0", "a1", "a2", "a3")]; ret = 0
        if nm == "ga": evs.append(nm); ret = ga
        elif nm == "gb": evs.append(nm); ret = gb
        elif nm == "now": evs.append(nm); ret = now
        elif nm == "send": evs.append((nm, tuple(rb(mem, a[0], 12))))
        elif nm == "timer": evs.append((nm, a[0], a[1], a[2], a[3]))
        elif nm in ("notify", "tcb", "r9792"): evs.append((nm, a[0]))
        regs = dict(r, a0=ret); pc = r["ra"]
random.seed(32); n = 0; kinds = set(); sent = 0
for _ in range(60000):
    cfgp = 0x20500000; mem = {GP+84: cfgp & 255, GP+85: (cfgp >> 8) & 255, GP+86: (cfgp >> 16) & 255, GP+87: cfgp >> 24}
    for i in range(100): mem[cfgp+i] = random.randrange(256)
    mem[cfgp+96] = random.choice([0, 0x40, 0xc0, random.randrange(256)]); mem[GP+357] = random.choice([3, 3, 3, 1, 2, 4, 5])
    for k in range(4): mem[U+k] = random.choice([0, 1, 2, 3, 4, 5, 7, random.randrange(256)])
    put(mem, U+4, random.choice([0, 0, 1000, 5000]), 4)
    msg = 0x20700000; f = [random.randrange(256) for _ in range(12)]
    if random.random() < .5: f[6] = (f[6] & 31) | (mem[U+2] << 5 & 255); f[5] = (f[5] & ~0x30 & 255) | ((mem[U] & 3) << 4)
    if random.random() < .4: f[6] = (f[6] & ~28 & 255) | random.choice([4, 8, 12, 0])
    for i, b in enumerate(f): mem[msg+i] = b
    kind = random.choice(["sync", "sync", "sync", "sched", "seta", "geta", "setb", "getb"]); kinds.add(kind)
    ga, gb = random.choice([0, 0, 1]), random.choice([0, 0, 1]); now = random.choice([0, 500, 999, 1000, 4999, 5000, 9000])
    base = {"sp": 0x30000000, "gp": GP, "ra": DONE}; m0 = dict(mem); u = [g(m0, U+k) for k in range(4)]; dl = g(m0, U+4, 4); kv = g(m0, GP+357); c96 = g(m0, cfgp+96); exp = []
    if kind == "sync":
        evs, r = drive(0xb402, dict(base, a0=msg), mem, ga, gb, now)
        if kv == 3:
            c = list(f); b = c[6] >> 5
            if u[2] != b: u[2] = b; u[3] = b; exp.append(("notify", 0))
            ch = 0
            if u[2] != u[3]: c[6] = (c[6] & 31) | (u[3] << 5) & 255; ch = 1
            a = (c[5] >> 4) & 3
            if u[0] != a: u[0] = a; u[1] = a
            if u[0] != u[1]: c[5] = (c[5] & ~0x30 & 255) | ((u[1] & 3) << 4); ch = 1
            done = False
            if dl:
                exp.append("now")
                if now < dl:
                    exp.append("ga")
                    if not ga:
                        exp.append("gb")
                        if not gb and (((c[6] & 28) - 4) & 248) != 0:
                            c[5] = 101; c[6] = (c[6] & ~28 & 255) | 4; exp.append(("send", tuple(c))); done = True
                if not done: exp.append(("tcb", 0))
            if not done and ch: exp.append(("send", tuple(c)))
    elif kind == "sched":
        evs, r = drive(0xb520, dict(base), mem, ga, gb, now)
        if (c96 & 192) and ((kv - 1) & 255) <= 3:
            exp.append("ga")
            if not ga:
                exp.append("gb")
                if not gb: exp.append(("timer", 0xb29a, 0, 3000, 0))
    elif kind == "seta":
        v = random.choice([0, 1, 7]); evs, r = drive(0xb572, dict(base, a0=v), mem, ga, gb, now); u[1] = int(v == 0) + 1; exp = [("r9792", v)]
    elif kind == "geta": evs, r = drive(0xb584, dict(base), mem, ga, gb, now); assert r["a0"] == int(u[1] == 1)
    elif kind == "setb":
        v = random.choice([0, 1, 7]); evs, r = drive(0xb594, dict(base, a0=v), mem, ga, gb, now); u[3] = 4 if v else 1; exp = [("r9792", v), ("notify", 0)]
    else: evs, r = drive(0xb5b4, dict(base), mem, ga, gb, now); assert r["a0"] == int(u[3] >= 2)
    assert evs == exp, (kind, evs, exp)
    assert [g(mem, U+k) for k in range(4)] == u and g(mem, U+4, 4) == dl, kind
    sent += any(isinstance(e, tuple) and e[0] == "send" for e in evs); n += 1
res = {"cases": n, "sent": sent, "kinds": sorted(kinds)}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
