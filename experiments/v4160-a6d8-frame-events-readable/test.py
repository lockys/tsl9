import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; B8202 = 0x2000bee1; S = 0x2000bed0; W272 = 0x2000c272
CALL = {0x13c4e: "changed", 0xcd44: "cd44", 0x167a6: "event", 0xfd64: "fd64", 0xfd5e: "fd5e", 0xfe6a: "fe6a", 0xa4ee: "poll", 0x9124: "timer", 0x179fc: "tail", 0x4c000: "fill"}
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def drive(pc, regs, mem, cd44, fd64):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=3000)
        if pc == DONE: return evs, r
        nm = CALL[pc]; a = [r[x] for x in ("a0", "a1", "a2", "a3")]; ret = 0
        if nm == "cd44": evs.append(nm); ret = cd44
        elif nm == "fd64": evs.append(nm); ret = fd64
        elif nm == "timer": evs.append((nm, a[0], a[1], a[2], a[3]))
        elif nm == "tail": evs.append((nm, a[0], a[1])); 
        elif nm == "fill": evs.append((nm, a[0], a[1], a[2]))
        elif nm in ("changed",): evs.append(nm)
        else: evs.append((nm, a[0]))
        regs = dict(r, a0=ret); pc = r["ra"]
random.seed(26); n = 0; kinds = set(); stage_cov = set()
for _ in range(60000):
    mem = {GP+357: random.choice([5, 10, 3, 0]), B8202: random.choice([0, 1, 2]), 0x40048: 0, 0x40049: 0xc0, 0x4004a: 4}
    for k in range(13): mem[S+k] = random.choice([0, 0, 1, 2, 3, 7, random.randrange(256)])
    for k in (4, 5): mem[S+k] = random.choice([0, 1, 2, 3, 4])
    for k in (6, 7, 9): mem[S+k] = random.randrange(4)
    for k in (8, 10, 11): mem[S+k] = random.randrange(2)
    mem[S+12] = random.choice([0, 1, 7, 3]); mem[GP+181] = random.choice([0, 1, 2, 3])
    put(mem, W272, random.getrandbits(16), 2)
    msg = 0x20700000; f = [random.randrange(256) for _ in range(12)]
    if random.random() < .5: f[3] = (f[3] & 0xf0) | random.choice([0, 1, 2, 3, 4, 5, 6, 10, 15]); f[3] = (f[3] & 0xf0) | (random.randrange(4) | random.randrange(4) << 2)
    if random.random() < .5: f[3] = (f[3] & 0x0f) | random.choice([0, 1, 7, 3]) << 4
    for i, b in enumerate(f): mem[msg+i] = b
    kind = random.choice(["ev", "ev", "ev", "ev", "nz", "pack", "pair", "hi", "mode", "clear"]); kinds.add(kind)
    base = {"sp": 0x30000000, "gp": GP, "ra": DONE}; cd44 = random.choice([0, 1]); fd64 = random.choice([0, 1, 1])
    m0 = dict(mem); st = {k: g(m0, S+k) for k in range(13)}; l181 = g(m0, GP+181); kv = g(m0, GP+357); en = g(m0, B8202); exp = []
    if kind == "ev":
        evs, r = drive(0xa6d8, dict(base, a0=msg), mem, cd44, fd64)
        b7, b3 = f[7], f[3]; fa, fb, fc, fd, fe = b3 & 3, (b3 >> 2) & 3, (b7 >> 4) & 3, b7 & 1, (b7 >> 6) & 1
        if (st[6], st[7], st[9], st[11], st[10]) != (fa, fb, fc, fd, fe):
            st[9], st[6], st[7], st[11], st[10] = fc, fa, fb, fd, fe; exp.append("changed")
        fl = (b7 >> 2) & 1
        if st[8] != fl:
            st[8] = fl; exp.append("cd44")
            if not cd44: exp.append(("event", int(st[8] == 0) + 84))
            exp.append("changed")
        st[12] = b3 >> 4
        if l181 == 0:
            exp.append("fd64")
            if fd64 == 1: l181 = 2 if st[12] else 1
        elif l181 == 1:
            if st[12]: l181 = 2
        elif l181 == 2:
            if not st[12]: l181 = 0; exp.append(("fd5e", 0))
        ia, ib = (fa - 1) & 255, (fb - 1) & 255; sa, sbb = st[4], st[5]
        if sa == 1:
            if ia > 1 and ib > 1: st[4] = 2; exp.append(("timer", 0xa4cc, 0, 450 if kv in (5, 10) else 250, 0))
        elif sa == 0:
            if ia <= 1:
                if ib <= 1:
                    if st[12] in (1, 7) and sbb != 3: st[5] = 3; exp.append(("event", 94))
                elif sbb != 1: st[5] = 1; exp += [("poll", 1), ("event", 106), ("event", 108)]
            elif ib <= 1:
                if sbb != 2: st[5] = 2; exp += [("poll", 2), ("event", 107), ("event", 108)]
            elif sbb != 0:
                if sbb <= 2: exp += [("fe6a", 0), ("poll", 0), ("event", int(en != 0) + 96), ("event", 109)]; st[5] = 0; st[0] = 0
                elif sbb == 3: exp.append(("event", 95)); st[5] = 0; st[0] = 0
                else: st[5] = 0; st[0] = 0
        elif sa == 2:
            if ia <= 1 or ib <= 1: st[4] = 0
        exp.append(("tail", fa, fb))
        assert g(mem, GP+181) == l181
    elif kind == "nz": evs, r = drive(0xa968, dict(base), mem, cd44, fd64); assert r["a0"] == int(st[1] != 0)
    elif kind == "pack":
        evs, r = drive(0xa976, dict(base), mem, cd44, fd64)
        a = (int(((st[9] - 1) & M) < 2) | (st[8] << 1)); b = 4 if st[8] else (st[11] << 2); assert r["a0"] == (a | (st[10] << 3) | b) & 255, (r["a0"], a, b)
    elif kind == "pair": evs, r = drive(0xa9bc, dict(base), mem, cd44, fd64); assert r["a0"] == int(st[6] == 2) | (2 if st[7] == 2 else 0)
    elif kind == "hi": evs, r = drive(0xa9de, dict(base), mem, cd44, fd64); assert r["a0"] == st[12]
    elif kind == "mode":
        evs, r = drive(0xa9e8, dict(base), mem, cd44, fd64); w = g(m0, W272, 2); a, b = (w >> 4) & 3, (w >> 12) & 3
        assert r["a0"] == (1 if a == 1 else 1 if b == 1 else 2 if a == 2 else 2 if b == 2 else 0)
    else:
        evs, r = drive(0xaa18, dict(base), mem, cd44, fd64); exp = [("fill", 0x2000bed0, 0, 13)]
    assert evs == exp, (kind, evs, exp)
    for k, v in st.items():
        if kind == "clear": break
        assert g(mem, S+k) == v, (kind, k, g(mem, S+k), v)
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
