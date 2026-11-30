import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; T = 0x2000bee0; B8202 = 0x2000bee1
FILL, REG, ARM = 0x4c000, 0x4c010, 0x4c020
CALL = {FILL: "fill", REG: "reg", ARM: "arm", 0x12a08: "send", 0xd052: "probe", 0x9508: "p0", 0xf666: "f666", 0x9792: "r9792", 0x13d48: "notify", 0xed00: "crc"}
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def rb(m, a, n): return [m.get(a+j, 0) for j in range(n)]
def drive(pc, regs, mem, probe, crc, rid):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=2000)
        if pc == DONE: return evs, r
        nm = CALL[pc]; a = [r[x] for x in ("a0", "a1", "a2", "a3")]; ret = 0
        if nm == "fill": evs.append((nm, a[0], a[1], a[2]))
        elif nm == "reg": evs.append((nm, a[0])); ret = rid
        elif nm == "arm": evs.append((nm, a[0], a[1], a[2]))
        elif nm == "send": evs.append((nm, tuple(rb(mem, a[0], 12))))
        elif nm == "probe": evs.append(nm); ret = probe
        elif nm == "crc": evs.append((nm, tuple(rb(mem, a[0], a[1])), a[1])); ret = crc
        elif nm in ("p0", "r9792", "notify"): evs.append((nm, a[0]))
        else: evs.append(nm)
        regs = dict(r, a0=ret); pc = r["ra"]
random.seed(30); n = 0; kinds = set()
for _ in range(40000):
    mem = {B8202: random.choice([0, 1, 1]), 0x40048: FILL & 255, 0x40049: (FILL >> 8) & 255, 0x4004a: 4}
    put(mem, 0x40080, REG, 4); put(mem, 0x4022c, ARM, 4)
    for k in range(12): mem[T+k] = random.choice([0, 0, 1, 2, random.randrange(256)])
    mem[0x2000bed1] = random.choice([0, 0, 1, 2])
    for k in range(192, 200): mem[GP+k] = random.choice([0, 1, 2, 3, 5, 0x80, 0x81, 0x82, 0x83, random.randrange(256)])
    msg = 0x20700000; f = [random.randrange(256) for _ in range(12)]
    for i, b in enumerate(f): mem[msg+i] = b
    kind = random.choice(["sel", "pend", "clr", "ramp", "rinit", "stamp", "req", "get", "step"]); kinds.add(kind)
    probe = random.choice([0, 1, 1, 2]); crc = random.randrange(256); rid = random.randrange(256)
    base = {"sp": 0x30000000, "gp": GP, "ra": DONE}; m0 = dict(mem); gp = {k: g(m0, GP+k) for k in range(192, 200)}; exp = []
    if kind == "sel":
        evs, r = drive(0xb082, dict(base), mem, probe, crc, rid); st = g(m0, T+1) != 0   # 0xa968 reads T+1 as state
        exp = []; assert r["a0"] == (2 if g(m0, 0x2000bed1) else 1 if g(m0, B8202) else 3 if g(m0, T+9) == 2 else 0)
    elif kind == "pend": v = random.randrange(256); evs, r = drive(0xb0b0, dict(base, a0=v), mem, probe, crc, rid); assert g(mem, T+11) == v
    elif kind == "clr": evs, r = drive(0xb0ba, dict(base), mem, probe, crc, rid); exp = [("fill", 0x2000bee0, 0, 12)]
    elif kind == "ramp":
        a1 = random.choice([0, 1, 2, 3, 255]); evs, r = drive(0xb0d0, dict(base, a1=a1), mem, probe, crc, rid)
        if a1 & 1:
            for k in (193, 194, 195):
                if gp[k] <= 2: gp[k] += 1
            assert r["a0"] == a1 ^ 1
        else: assert r["a0"] == 0
    elif kind == "rinit":
        evs, r = drive(0xb0fc, dict(base), mem, probe, crc, rid); exp = [("fill", GP+192, 0, 4), ("reg", 0xb0d0), ("arm", rid, 1, 1600)]
        gp[192], gp[193], gp[194], gp[195] = rid, 3, 3, 3
    elif kind == "stamp":
        evs, r = drive(0xb14a, dict(base, a0=msg), mem, probe, crc, rid)
        if gp[197]:
            gp[197] = 0; c = list(f); c[3] = (c[3] & ~0x78 & 255) | 0x48; c[4] |= 4; exp = [("send", tuple(c))]
    elif kind == "req":
        v = random.choice([0, 1, 5]); evs, r = drive(0xb176, dict(base, a0=v), mem, probe, crc, rid)
        exp = ["probe"]
        if probe != 1: exp.append(("p0", 0))
        else:
            gp[196] = v; gp[197] = v
            if not v: exp.append("f666")
            exp.append(("r9792", v))
        exp.append(("notify", 0))
    elif kind == "get": evs, r = drive(0xb1b0, dict(base), mem, probe, crc, rid); assert r["a0"] == gp[196]
    else:
        evs, r = drive(0xb1b6, dict(base, a0=msg), mem, probe, crc, rid)
        if gp[198] & 0x80:
            st = gp[198] & 127; gp[198] = st; c = list(f)
            if st <= 1: c[3] = (c[3] & ~0x1c & 255) | ((st & 7) << 2)
            elif st == 2: c[3] = (c[3] & ~0x1c & 255) | 0x18
            c[9] = (c[9] + 16) & 255; exp.append(("crc", tuple(c[:7]), 7)); c[10] = crc; exp.append(("send", tuple(c)))
    assert evs == exp, (kind, evs, exp)
    for k, v in gp.items(): assert g(mem, GP+k) == v, (kind, k, g(mem, GP+k), v)
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
