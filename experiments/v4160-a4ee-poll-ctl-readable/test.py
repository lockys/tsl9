import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; B8202 = 0x2000bee1; S = 0x2000bed0
CALL = {0xabf2: "busy", 0x9124: "timer", 0x90b0: "cancel", 0x13d48: "notify"}
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def drive(pc, regs, mem, busy):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=2000)
        if pc == DONE: return evs, r
        nm = CALL[pc]; a = [r[x] for x in ("a0", "a1", "a2", "a3")]; ret = 0
        if nm == "busy": evs.append(nm); ret = busy
        elif nm == "timer": evs.append((nm, a[0], a[1], a[2], a[3]))
        else: evs.append((nm, a[0]))
        regs = dict(r, a0=ret); pc = r["ra"]
random.seed(25); n = 0; kinds = set()
for _ in range(30000):
    cfgp = 0x20500000; mem = {GP+84: cfgp & 255, GP+85: (cfgp >> 8) & 255, GP+86: (cfgp >> 16) & 255, GP+87: cfgp >> 24}
    for i in range(16): mem[cfgp+i] = random.choice([0, 6, 32, 38, 0x20, 0x12, random.randrange(256)])
    mem[B8202] = random.choice([0, 1, 1, 2]); mem[GP+353] = random.choice([0, 1, 1]); mem[GP+357] = random.randrange(0, 8); mem[GP+364] = random.choice([0, 1, 1])
    for k in range(5): mem[S+k] = random.choice([0, 0, 1, 2, 3])
    kind = random.choice(["ev", "ev", "ev", "latch", "stop", "resume"]); kinds.add(kind)
    m0 = dict(mem); st = {k: g(m0, S+k) for k in range(5)}; busy = random.choice([0, 1]); cfg = [g(m0, cfgp+i) for i in range(16)]
    base = {"sp": 0x30000000, "gp": GP, "ra": DONE}; exp = []; en = g(m0, B8202); kv = g(m0, GP+357); f353 = g(m0, GP+353)
    def ready():
        v = (kv - 1) & 255
        if v > 1: return 0 if en else 1
        exp.append("busy"); return ((en & 1) if en else 1) if busy else (en & 1)
    if kind == "ev":
        x = random.choice([0, 1, 2, 3, 4, 300, random.getrandbits(32)]); evs, r = drive(0xa4ee, dict(base, a0=x), mem, busy)
        if ((x - 1) & 255) > 1:
            if st[1] == 2:
                if not ready(): st[1] = 1
                else: st[1] = 3; st[2] = 0; exp.append(("timer", 0xa3cc, 0, ((cfg[6] >> 1) & 7) * 1000 + 100, 0))
        elif not en:
            if st[1] == 3: st[1] = 2; exp.append(("cancel", 0xa3cc))
        else:
            c4 = cfg[4]
            if st[0]:
                st[0] = 0; ok = True
                if c4 & 32:
                    ok = not (c4 & 6) and bool(f353)
                else:
                    if not (c4 & 6) or not st[1] or f353: ok = False
                    else: st[1] = 2; exp.append(("cancel", 0xa3cc))
                if ok and ((kv - 1) & 255) <= 3: st[3] = x & 255; exp.append(("timer", 0xa4cc, 0, 500, 0))
            elif (c4 & 38) == 32 and f353 and g(m0, GP+364): st[3] = x & 255; exp.append(("timer", 0xa4d8, 0, 500, 0))
    elif kind == "latch": evs, r = drive(0xa658, dict(base), mem, busy); st[0] = 1
    elif kind == "stop":
        evs, r = drive(0xa664, dict(base), mem, busy); c4 = cfg[4]
        if (c4 & 6) and not ((c4 & 32) | st[1]): st[1] = 1; exp += [("cancel", 0xa3cc), ("notify", 0)]
    else:
        evs, r = drive(0xa6aa, dict(base), mem, busy)
        if st[1]: st[1] = 0; exp += [("cancel", 0xa3cc), ("notify", 0)]
    assert evs == exp, (kind, evs, exp)
    for k, v in st.items(): assert g(mem, S+k) == v, (kind, k, g(mem, S+k), v)
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
