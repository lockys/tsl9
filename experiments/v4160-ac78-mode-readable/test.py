import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; B8202 = 0x2000bee1; T = 0x2000bee0
CALL = {0xd052: "probe", 0xa664: "stop", 0xaa60: "pstart", 0xaaa0: "pstop", 0xa024: "rearm", 0x9124: "timer", 0x90b0: "cancel", 0xac0a: "request", 0x10402: "metric", 0x167a6: "event", 0x13d48: "notify", 0x13c4e: "changed"}
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def drive(pc, regs, mem, probe, metric):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=3000)
        if pc == DONE: return evs, r
        nm = CALL[pc]; a = [r[x] for x in ("a0", "a1", "a2", "a3")]; ret = 0
        if nm == "probe": evs.append(nm); ret = probe
        elif nm == "metric": evs.append(nm); ret = metric
        elif nm == "timer": evs.append((nm, a[0], a[1], a[2], a[3]))
        elif nm in ("cancel", "request", "event", "notify"): evs.append((nm, a[0]))
        else: evs.append(nm)
        regs = dict(r, a0=ret); pc = r["ra"]
random.seed(28); n = 0; kinds = set()
for _ in range(60000):
    cfgp = 0x20500000; mem = {GP+84: cfgp & 255, GP+85: (cfgp >> 8) & 255, GP+86: (cfgp >> 16) & 255, GP+87: cfgp >> 24}
    for i in range(8): mem[cfgp+i] = random.choice([0, 2, 4, 6, 32, 38, random.randrange(256)])
    mem[B8202] = random.choice([0, 1, 1]); mem[GP+354] = random.choice([0, 0, 1]); mem[GP+357] = random.randrange(0, 10)
    mem[T] = random.choice([0, 0, 1]); mem[T+2] = random.choice([0, 1])
    base = {"sp": 0x30000000, "gp": GP, "ra": DONE}; kind = random.choice(["disp", "disp", "set", "set", "adb8", "frame"]); kinds.add(kind)
    probe = random.choice([4, 4, 4, 3]); metric = random.choice([0, 1])
    m0 = dict(mem); st = {"lock": g(m0, T), "mode": g(m0, B8202), "flag": g(m0, T+2)}; c4 = g(m0, cfgp+4); alt = g(m0, GP+354); kv = g(m0, GP+357); exp = []
    # mode lives at T+1 == B8202 (same byte as the enabled flag read by 0x8202): keep that coupling explicit
    def mode_set(v):
        if st["mode"] == (v & 255): return
        st["mode"] = v & 255; exp.append(("event", int(v == 0) + 80))
        if st["mode"]:
            exp.append("rearm")
            if st["flag"]: st["flag"] = 0; exp.extend([("cancel", 0xaad8), "stop"])
            else: dispatch(3)
            exp.append("pstart")
        else: exp.append("pstop")
        exp.extend([("notify", 0), "changed"])
    def dispatch(s0):
        c = c4 & 6
        if not c or c4 & 32: return
        exp.append("probe")
        if probe != 4: return
        hit = (s0 == 1 and c == 2) or (s0 == 2 and c == 4) or (s0 == 3 and c == 6)
        if not hit: return
        if st["mode"]: exp.append("stop"); return
        st["flag"] = 1; exp.append(("timer", 0xaad8, 0, 2000, 0))
        if s0 != 1 or alt: return
        exp.append(("request", 1))
        if s0 < ((kv - 1) & 255): return
        exp.append("metric")
        if not metric: return
        if ((kv - 1) & 255) < 2 and not st["lock"]: mode_set(1)
    if kind == "disp":
        s0 = random.choice([1, 2, 3, 4, 0]); evs, r = drive(0xac78, dict(base, a0=s0), mem, probe, metric); dispatch(s0)
    elif kind == "set":
        v = random.choice([0, 1, 1, 2]); evs, r = drive(0xad48, dict(base, a0=v), mem, probe, metric); mode_set(v)
    elif kind == "adb8":
        v = random.choice([0, 1]); evs, r = drive(0xadb8, dict(base, a0=v), mem, probe, metric)
        if ((kv - 1) & 255) < 2 and not st["lock"]: mode_set(v)
    else:
        ptr = 0x20700000; b6 = random.randrange(256); mem[ptr+6] = b6; mem[ptr+7] = random.randrange(256); evs, r = drive(0xadd6, dict(base, a0=ptr), mem, probe, metric)
        if ((kv - 1) & 255) > 1 and not st["lock"]: mode_set(((b6 >> 5) & 1) if ((kv - 7) & 255) <= 1 else (b6 & 1))
    assert evs == exp, (kind, evs, exp)
    assert g(mem, T) == st["lock"] and g(mem, B8202) == st["mode"] and g(mem, T+2) == st["flag"], (kind,)
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
