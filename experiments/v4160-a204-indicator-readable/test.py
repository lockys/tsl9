import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; PROBE = 0x4c000; FILL = 0x4c010
B8202, B829E = 0x2000bee1, 0x2000bfb5
CALL = {0xb6ea: "show", 0xd05c: "alt", 0x10816: "fwd", 0x9124: "timer", PROBE: "probe", FILL: "fill"}
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def drive(pc, regs, mem, probe):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=3000)
        if pc == DONE: return evs, r
        nm = CALL[pc]; a = [r[x] for x in ("a0", "a1", "a2", "a3")]; ret = 0
        if nm == "probe": evs.append("probe"); ret = probe
        elif nm == "timer": evs.append((nm, a[0], a[1], a[2], a[3]))
        elif nm == "alt": evs.append((nm, a[0], a[1], a[2]))
        elif nm == "fill": evs.append((nm, a[0], a[1], a[2]))
        else: evs.append((nm, a[0]))
        regs = dict(r, a0=ret); pc = r["ra"]
random.seed(23); n = 0; kinds = set()
for _ in range(20000):
    mem = {}; put(mem, 0x40038, PROBE, 4); put(mem, 0x40048, FILL, 4)
    cfgp = 0x20500000; put(mem, GP+84, cfgp, 4)
    for i in range(16): mem[cfgp+i] = random.randrange(256)
    mem[B8202] = random.choice([0, 1, 1]); mem[B829E] = random.choice([0, 1, 1, 2])
    for k in (172, 174, 175, 176, 178, 179, 180): mem[GP+k] = random.choice([0, 0, 1, 2, 3])
    for k in (193, 194, 195): mem[GP+k] = random.randrange(5)
    probe = random.getrandbits(32); base = {"sp": 0x30000000, "gp": GP, "ra": DONE}
    kind = random.choice(["step", "step", "tick", "event", "clear"]); kinds.add(kind)
    m0 = dict(mem); regs = dict(base)
    if kind == "step": trig = random.choice([0, 0, 1, 2, 200, random.getrandbits(32)]); regs["a0"] = trig; entry = 0xa204
    elif kind == "tick": entry = 0xa2ea; trig = 1
    elif kind == "event": v = random.choice([0, 1, 5, 40, random.getrandbits(8)]); regs["a0"] = v; entry = 0xa2ee
    else: entry = 0xa37c
    evs, r = drive(entry, regs, mem, probe)
    s = {k: g(m0, GP+k) for k in (172, 174, 175, 176, 178, 179, 180)}; cfg = [g(m0, cfgp+i) for i in range(16)]; exp = []
    def step(t):
        if s[172]:
            if t and g(m0, B8202): exp.append(("alt", 3, 1, 0))
            return
        if not t:
            if not s[179]: return
            s[179] = (s[179] - 1) & 255
            if s[179]: return
            s[178] = int(not s[178])
        else:
            if s[179]: return
            s[179] = t & 255; m = cfg[4] >> 6
            s[180] = int(not s[180]) if m == 2 else (3 if m > 2 else m)
            k = cfg[9] & 3
            if k == 1: s[178] = 1
            elif k == 0: s[178] = 0
            elif k > 2: exp.append("probe"); s[178] = probe & 1
        if s[180]: exp.append(("show", (10 if s[178] else 12) if s[180] == 3 else (11 if s[178] else 9)))
        elif not s[174]: exp.append(("show", 3 if s[178] else 1))
    if kind == "step": step(trig)
    elif kind == "tick": step(1)
    elif kind == "event":
        if g(m0, B829E) != 1: exp.append(("fwd", v))
        else:
            lvl = (cfg[5] & 3) + 1
            if lvl & 1: step(v)
            if lvl & 2:
                leaf = 0 if (cfg[4] & 8) else int(g(m0, GP+193+2) < 3)
                if leaf and v and (cfg[3] & 15) != 15:
                    s[176] = (s[176] + 1) & 3; s[175] = 1; exp.append(("timer", 0x9f74, 0, v * 1000, 0))
    else: exp.append(("fill", GP+172, 0, 5))
    assert evs == exp, (kind, evs, exp)
    for k, v in s.items(): assert g(mem, GP+k) == v, (kind, k, g(mem, GP+k), v)
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
