import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; B8202 = 0x2000bee1; S = 0x2000bed0
CALL = {0xabf2: "busy", 0xab5e: "status", 0x10402: "ma", 0x10556: "mb", 0xac0a: "finish", 0x9124: "timer", 0x90b0: "cancel", 0xb6f4: "basic", 0xcd58: "pair"}
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def drive(pc, regs, mem, busy, status, ma, mb):
    evs = []; busy = list(busy)
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=2000)
        if pc == DONE: return evs, r
        nm = CALL[pc]; a = [r[x] for x in ("a0", "a1", "a2", "a3")]; ret = 0
        if nm == "busy": evs.append(nm); ret = busy.pop(0)
        elif nm == "status": evs.append(nm); ret = status
        elif nm == "ma": evs.append(nm); ret = ma
        elif nm == "mb": evs.append(nm); ret = mb
        elif nm == "timer": evs.append((nm, a[0], a[1], a[2], a[3]))
        else: evs.append((nm,) + tuple(a[:{"finish": 1, "cancel": 1, "basic": 1, "pair": 2}[nm]]))
        regs = dict(r, a0=ret); pc = r["ra"]
random.seed(24); n = 0; kinds = set()
for _ in range(20000):
    mem = {GP+357: random.randrange(0, 14), B8202: random.choice([0, 1, 2, 3])}
    for k in range(5): mem[S+k] = random.choice([0, 0, 1, 2, 28, 29, random.randrange(256)])
    base = {"sp": 0x30000000, "gp": GP, "ra": DONE}; kind = random.choice(["ready", "poll", "poll", "from", "latch", "code"]); kinds.add(kind)
    m0 = dict(mem); kindv = mem[GP+357]; en = mem[B8202]; st = {k: g(m0, S+k) for k in range(5)}
    busy = [random.choice([0, 1]) for _ in range(2)]; status = random.choice([0, 2, 1]); ma = random.choice([0, 34, 35, 100]); mb = random.choice([0, 60, 61, 200])
    exp = []; bq = list(busy)
    def ready():
        v = (kindv - 1) & 255
        if v > 1: return 0 if en else 1
        exp.append("busy"); b = bq.pop(0)
        return ((en & 1) if en else 1) if b else (en & 1)
    def code(x, y):
        if ((x - 1) & 255) > 1: return
        if kindv <= 10 and (1630 >> kindv) & 1:
            c = (6 if x == 2 else 2) if y else (4 if x == 2 else 8); exp.append(("pair", c, 4)); return
        t = (x - 2) & M; c = int(t != 0) if y else int(t == 0); exp.append(("basic", c + 6))
    if kind == "ready":
        evs, r = drive(0xa38e, dict(base), mem, busy, status, ma, mb); res = ready(); assert r["a0"] == res
    elif kind == "poll":
        evs, r = drive(0xa3cc, dict(base), mem, busy, status, ma, mb)
        exp.append("ma"); cond = 0
        if ma > 34: exp.append("mb"); cond = int(mb < 61)
        exp.append("busy"); b = bq.pop(0)
        if b: exp.append("status"); go = bool(cond) if status == 2 else False
        else: go = bool(cond)
        if go:
            st[1] = 1
            if ready(): exp.append(("finish", 1))
        else:
            st[2] = (st[2] + 1) & 255
            if st[2] > 29: st[2] = 0; st[1] = 1; exp.append(("cancel", 0xa3cc))
            else: exp.append(("timer", 0xa3cc, 0, 1000, 0))
    elif kind == "from":
        evs, r = drive(0xa4cc, dict(base), mem, busy, status, ma, mb); code(st[3], 0)
    elif kind == "latch":
        evs, r = drive(0xa4d8, dict(base), mem, busy, status, ma, mb); st[4] = 1; code(st[3], 1)
    else:
        x, y = random.choice([0, 1, 2, 3, 300]), random.choice([0, 1, 5])
        evs, r = drive(0xa476, dict(base, a0=x, a1=y), mem, busy, status, ma, mb); code(x, y)
    assert evs == exp, (kind, evs, exp)
    for k, v in st.items(): assert g(mem, S+k) == v, (kind, k)
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
