import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; U = 0x2000beec; V = 0x2000bf00; B233, B234 = 0x2000c233, 0x2000c234; FILL = 0x4c000
CALL = {FILL: "fill", 0x82a8: "rec", 0xc7e8: "c7e8", 0x12a08: "send", 0x9124: "timer", 0x171de: "r171de", 0x9fc8: "r9fc8"}
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def rb(m, a, n): return [m.get(a+j, 0) for j in range(n)]
def drive(pc, regs, mem, rec, c7, c7out):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=2000)
        if pc == DONE: return evs, r
        nm = CALL[pc]; a = [r[x] for x in ("a0", "a1", "a2", "a3")]; ret = 0
        if nm == "fill": evs.append((nm, a[0], a[1], a[2]))
        elif nm == "rec":
            evs.append((nm, a[0], a[1]))
            for j, b in enumerate(rec): mem[a[2]+j] = b
        elif nm == "c7e8":
            evs.append(nm); mem[a[0]] = c7out; ret = c7
        elif nm == "send": evs.append((nm, tuple(rb(mem, a[0], 12))))
        elif nm == "timer": evs.append((nm, a[0], a[1], a[2], a[3]))
        else: evs.append(nm)
        regs = dict(r, a0=ret); pc = r["ra"]
random.seed(33); n = 0; kinds = set()
for _ in range(60000):
    mem = {0x40048: FILL & 255, 0x40049: (FILL >> 8) & 255, 0x4004a: 4, B233: random.randrange(256), B234: random.randrange(256), GP+357: random.randrange(0, 12)}
    for k in range(4): mem[U+k] = random.randrange(256)
    for k in range(16): mem[V+k] = random.randrange(256)
    kind = random.choice(["commit", "clear", "fwd", "ma", "pa", "mb", "pb", "cset", "creq"]); kinds.add(kind)
    rec = [random.randrange(256) for _ in range(12)]; rec[2] = random.choice([0, 1, 5]); c7 = random.choice([0, 1, 2, 3]); c7out = random.randrange(256)
    base = {"sp": 0x30000000, "gp": GP, "ra": DONE}; m0 = dict(mem); u = [g(m0, U+k) for k in range(4)]; kv = g(m0, GP+357); exp = []
    entry = {"commit": 0xb5c6, "clear": 0xb5e0, "fwd": 0xb5f6, "ma": 0xb664, "pa": 0xb67a, "mb": 0xb6a8, "pb": 0xb6bc, "cset": 0xb6ea, "creq": 0xb6f4}[kind]
    a0 = random.choice([0, 1, 5, 11, 12, 17, 18, 19, 255]) if kind in ("cset", "creq") else 0
    evs, r = drive(entry, dict(base, a0=a0), mem, rec, c7, c7out)
    if kind == "commit": u[3] = u[2]; u[1] = u[0]
    elif kind == "clear": exp = [("fill", U, 0, 16)]
    elif kind == "fwd":
        exp = [("rec", 1, 10)]
        if rec[2]:
            exp.append("c7e8")
            if c7:
                fr = list(rec)
                if ((kv - 7) & 255) <= 1: fr[9] = (fr[9] & ~16 & 255) | (int(c7 == 1) << 4)
                else: fr[8] = (fr[8] & 63) | ((2 if c7 == 1 else 1) << 6)
                exp.append(("send", tuple(fr)))
    elif kind == "ma": assert r["a0"] == int((g(m0, B233) & 96) == 64)
    elif kind == "mb": assert r["a0"] == int((g(m0, B234) & 48) == 32)
    elif kind == "pa":
        fl = int((g(m0, B233) & 96) == 64); assert g(mem, V) == fl
        if fl: exp = [("timer", 0xb67a, 0, 100, 0)]
    elif kind == "pb":
        fl = int((g(m0, B234) & 48) == 32); assert g(mem, V+1) == fl
        if fl: exp = [("timer", 0xb6bc, 0, 100, 0)]
    elif kind == "cset": assert g(mem, V+12) == a0 & 255
    else:
        if ((a0 - 1) & 255) <= 17:
            exp = ["r171de"] + (["r9fc8"] if a0 <= 11 or a0 == 18 else []); assert g(mem, V+12) == a0
        else: assert g(mem, V+12) == g(m0, V+12)
    assert evs == exp, (kind, evs, exp)
    assert [g(mem, U+k) for k in range(4)] == u, kind
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
