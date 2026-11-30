import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; B8202 = 0x2000bee1; T = 0x2000bee0; BITS = 0x2000c268
CALL = {0x17344: "act", 0x9124: "timer", 0x90b0: "cancel", 0x167a6: "event", 0xb6f4: "out", 0x13c4e: "changed", 0xd05c: "alt"}
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=3000)
        if pc == DONE: return evs, r
        nm = CALL[pc]; a = [r[x] for x in ("a0", "a1", "a2", "a3")]
        n = {"act": 2, "timer": 4, "cancel": 1, "event": 1, "out": 1, "changed": 0, "alt": 3}[nm]
        evs.append((nm,) + tuple(a[:n])); regs = dict(r, a0=0); pc = r["ra"]
random.seed(27); n = 0; kinds = set()
for _ in range(50000):
    cfgp = 0x20500000; mem = {GP+84: cfgp & 255, GP+85: (cfgp >> 8) & 255, GP+86: (cfgp >> 16) & 255, GP+87: cfgp >> 24}
    for i in range(8): mem[cfgp+i] = random.choice([0, 16, 0x10, random.randrange(256)])
    mem[B8202] = random.choice([0, 1, 1]); mem[GP+364] = random.choice([0, 1, 1]); mem[GP+354] = random.choice([0, 0, 1])
    for k in range(10): mem[T+k] = random.choice([0, 0, 1, 2, 5, random.randrange(256)])
    put(mem, BITS, random.getrandbits(16), 2); mem[0x20600000] = random.randrange(3); mem[0x20600001] = random.randrange(3)
    base = {"sp": 0x30000000, "gp": GP, "ra": DONE}; kind = random.choice(["pulse", "start", "stop", "f2", "f6", "f4", "o13", "track", "g", "set8", "frame", "lock", "bit8", "req"]); kinds.add(kind)
    m0 = dict(mem); t = {k: g(m0, T+k) for k in range(10)}; c4 = g(m0, cfgp+4); en = g(m0, B8202); gate = g(m0, GP+364); alt = g(m0, GP+354); bits = g(m0, BITS, 2); exp = []
    if kind == "pulse":
        evs, r = drive(0xaa2e, dict(base), mem)
        if c4 & 16 and en and not gate: exp.append(("act", 1, 0))
    elif kind == "start":
        evs, r = drive(0xaa60, dict(base), mem)
        if c4 & 16 and not gate: exp += [("timer", 0xaa2e, 1, 1000, 0), ("act", 1, 0)]
    elif kind == "stop":
        evs, r = drive(0xaaa0, dict(base), mem)
        if c4 & 16 and gate: exp += [("cancel", 0xaa2e), ("act", 0, 0)]
    elif kind == "f2": evs, r = drive(0xaad8, dict(base), mem); t[2] = 0
    elif kind == "f6": evs, r = drive(0xaae2, dict(base), mem); t[6] = 0; exp.append(("event", 156))
    elif kind == "f4": evs, r = drive(0xaaf2, dict(base), mem); t[4] = 0; exp.append(("event", 154))
    elif kind == "o13": evs, r = drive(0xab02, dict(base), mem); exp.append(("out", 13))
    elif kind == "track":
        val = random.choice([0, 1, 5, 200]); ev = random.randrange(256); cb = 0x9000 + random.randrange(100)
        evs, r = drive(0xab08, dict(base, a0=0x20600000, a1=0x20600001, a2=val, a3=ev, a4=cb), mem)
        once, slot = g(m0, 0x20600000), g(m0, 0x20600001)
        if slot != val:
            if val:
                if not once: exp.append(("event", ev))
                exp.append(("cancel", cb))
            else: exp.append(("timer", cb, 0, 1000, 0))
        assert g(mem, 0x20600001) == (val if slot != val else slot) and g(mem, 0x20600000) == (1 if (slot != val and val and not once) else once)
    elif kind == "g":
        which = random.choice([0xab5e, 0xab68, 0xab72]); evs, r = drive(which, dict(base), mem); assert r["a0"] == {0xab5e: t[9], 0xab68: t[8], 0xab72: t[7]}[which]
    elif kind == "set8":
        v = random.choice([0, 1, t[8], 5, 200]); evs, r = drive(0xab7c, dict(base, a0=v), mem)
        if t[8] == v: assert r["a0"] == 0
        else:
            if en: exp.append(("event", 150 if v < t[8] else 151 if v > t[8] else 0))
            t[8] = v; assert r["a0"] == 1
        exp = [e for e in exp if e[1] != 0]
    elif kind == "frame":
        ptr = 0x20700000; f4 = random.randrange(256); mem[ptr+4] = f4; evs, r = drive(0xabc4, dict(base, a0=ptr), mem)
        if not t[0]:
            v = ((f4 & 31) - 1) & 255
            if t[8] != v:
                if en: exp.append(("event", 150 if v < t[8] else 151))
                t[8] = v; exp.append(("changed",))
    elif kind == "lock": evs, r = drive(0xabf2, dict(base), mem); assert r["a0"] == t[0]
    elif kind == "bit8": evs, r = drive(0xabfc, dict(base), mem); assert r["a0"] == (bits >> 8) & 1
    else:
        x = random.choice([0, 1, 2]); evs, r = drive(0xac0a, dict(base, a0=x), mem); b8 = (bits >> 8) & 1
        if not alt:
            exp.append(("alt", 1, 1, 0) if not x else ("alt", 3, 2 if b8 else 1, 0))
        elif en != x:
            exp.append(("out", 13))
            if x and b8: exp.append(("timer", 0xab02, 0, 300, 0))
    assert evs == exp, (kind, evs, exp)
    for k, v in t.items(): assert g(mem, T+k) == v, (kind, k)
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
