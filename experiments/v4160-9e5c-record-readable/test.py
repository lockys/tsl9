import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; REC = 0x8077b00; COPY = 0x4c000; B8202 = 0x2000bee1
CALL = {COPY: "copy", 0x18e98: "unlock", 0x18e90: "cfg", 0x18ec4: "erase", 0x18ef2: "program", 0x18eb6: "lock", 0x937e: "tag", 0x9124: "timer", 0x17320: "r17320", 0x99e8: "park"}
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def rb(m, a, n): return [m.get(a+j, 0) for j in range(n)]
def drive(pc, regs, mem, env, csr=None):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=8000, csr=csr if csr is not None else {})
        if pc == DONE: return evs, r
        nm = CALL[pc]; a = [r[x] for x in ("a0", "a1", "a2", "a3")]
        if nm == "copy":
            data = rb(mem, a[1], a[2])
            for j, b in enumerate(data): mem[a[0]+j] = b
            evs.append(("copy", a[1], a[2], tuple(data)))
        elif nm == "program":
            evs.append(("program", a[0], tuple(rb(mem, a[1], 8)))); 
            if not env["bad"]:
                for j in range(256): mem[a[0]+j] = mem.get(a[1]+j, 0)
        elif nm in ("erase",): evs.append((nm, a[0]))
        elif nm == "timer": evs.append((nm, a[0], a[1], a[2], a[3]))
        elif nm == "park": evs.append((nm, a[0]))
        elif nm == "cfg": evs.append((nm, a[0]))
        else: evs.append((nm,))
        regs = dict(r, a0=0); pc = r["ra"]
random.seed(21); n = 0; kinds = set()
def newmem():
    mem = {}; put(mem, 0x4004c, COPY, 4)
    for i in range(256): mem[REC+i] = random.randrange(256)
    cfgp = 0x20500000; put(mem, GP+84, cfgp, 4); mem[cfgp+8] = random.choice([0, 16, 0x10, 0x20])
    for off in (169, 172, 173, 174, 175, 354): mem[GP+off] = random.choice([0, 0, 1, 2, 5, 24, 25])
    mem[B8202] = random.choice([0, 0, 3]); return mem
for _ in range(6000):
    kind = random.choice(["write", "read", "status", "tag", "norm", "wd", "c175", "upd", "flush", "get", "reset", "hold", "rearm", "arm", "retry", "restart"])
    mem = newmem(); env = {"bad": random.random() < .3}; base = {"sp": 0x30000000, "gp": GP, "ra": DONE}; m0 = dict(mem); mm = dict(mem); exp = []; csr = {}
    cfg8 = g(mem, GP+84, 4); cb4 = g(mem, cfg8+8) & 16
    if kind == "write":
        src = 0x20600000; rec = [random.randrange(256) for _ in range(8)]
        for i, b in enumerate(rec): mem[src+i] = b; mm[src+i] = b
        m0 = dict(mem); evs, r = drive(0x9e5c, dict(base, a0=src), mem, env)
        exp = [("copy", src, 8, tuple(rec)), ("unlock",), ("cfg", 49), ("erase", REC), ("program", REC, tuple(rec)), ("lock",)]
        if not env["bad"]: [put(mm, REC+i, v, 1) for i, v in enumerate(rec)]
    elif kind == "read":
        evs, r = drive(0x9e84, dict(base), mem, env); w0, w1 = g(mm, REC, 4), g(mm, REC+4, 4)
        exp = [("copy", REC, 8, tuple(rb(mm, REC, 8)))]; assert (r["a0"], r["a1"]) == (w0, w1)
    elif kind in ("status", "restart"):
        v = random.choice([0, 1, 7, g(mem, REC+4)]); evs, r = drive(0x9ea6 if kind == "status" else 0x9ee0, dict(base, a0=v), mem, env)
        if kind == "restart": v = 1
        tries = 5; ret = 1
        while tries:
            rc = rb(mm, REC, 8); exp.append(("copy", REC, 8, tuple(rc)))
            if rc[4] == v: ret = 0; break
            tries -= 1; rc[4] = v
            exp += [("copy", 0, 0, ()), ]  # placeholder replaced below
            exp.pop(); exp += [("copy", None, 8, tuple(rc)), ("unlock",), ("cfg", 49), ("erase", REC), ("program", REC, tuple(rc)), ("lock",)]
            if not env["bad"]:
                for i, b in enumerate(rc): mm[REC+i] = b
        if kind == "restart": exp.append(("park", 0))
        else: assert r["a0"] == ret
        evs = [(e[0], None, *e[2:]) if e[0] == "copy" and e[1] != REC else e for e in evs]
    elif kind in ("tag", "norm"):
        if kind == "tag":
            tg = random.getrandbits(16); evs, r = drive(0x9ef0, dict(base, a0=tg), mem, env); rc = rb(mm, REC, 8)
            exp = [("copy", REC, 8, tuple(rc))]; rc[2], rc[3] = tg & 255, tg >> 8
            exp += [("copy", None, 8, tuple(rc)), ("unlock",), ("cfg", 49), ("erase", REC), ("program", REC, tuple(rc)), ("lock",), ("tag",)]
            if not env["bad"]:
                for i, b in enumerate(rc): mm[REC+i] = b
        else:
            if random.random() < .5: mem[REC+1] = 16; mem[REC+4] = 0; mm[REC+1] = 16; mm[REC+4] = 0
            evs, r = drive(0x9f12, dict(base), mem, env); rc = rb(mm, REC, 8); exp = [("copy", REC, 8, tuple(rc))]; mm[GP+169] = 0
            if rc[1] != 16 or rc[4] != 0:
                rc[1] = 16; rc[4] = 0
                exp += [("copy", None, 8, tuple(rc)), ("unlock",), ("cfg", 49), ("erase", REC), ("program", REC, tuple(rc)), ("lock",)]
                if not env["bad"]:
                    for i, b in enumerate(rc): mm[REC+i] = b
            exp.append(("tag",))
        evs = [(e[0], None, *e[2:]) if e[0] == "copy" and e[1] != REC else e for e in evs]
    elif kind == "wd":
        evs, r = drive(0x9f4c, dict(base), mem, env); exp = []
        for off, v in ((0, 0x5555), (4, 3), (8, 1500), (0, 0xaaaa), (0, 0xcccc)): put(mm, 0x40003000+off, v, 4)
    elif kind == "c175": evs, r = drive(0x9f74, dict(base), mem, env); mm[GP+175] = 0
    elif kind == "upd":
        evs, r = drive(0x9f7a, dict(base), mem, env)
        mm[GP+172] = (((g(mm, GP+354) ^ 1) if g(mm, B8202) else 0) & 1) if cb4 else 0
    elif kind == "flush":
        evs, r = drive(0x9fb2, dict(base), mem, env)
        if g(mm, GP+174): mm[GP+174] = 0; exp = [("r17320",)]
    elif kind == "get": evs, r = drive(0x9fc2, dict(base), mem, env); assert r["a0"] == g(mm, GP+172)
    elif kind == "reset":
        evs, r = drive(0x9fc8, dict(base), mem, env); mm[GP+172] = 0
        if cb4 and g(mm, B8202) and g(mm, GP+354) == 0: exp = [("timer", 0x9f7a, 0, 10000, 0)]
    elif kind == "hold":
        lv = random.choice([0, 24, 25, 100, random.getrandbits(32)]); evs, r = drive(0xa00c, dict(base, a0=lv), mem, env)
        if lv > 24:
            if g(mm, GP+173) == 0:
                mm[GP+172] = 0
                if cb4 and g(mm, B8202) and g(mm, GP+354) == 0: exp = [("timer", 0x9f7a, 0, 10000, 0)]
        elif g(mm, GP+173): mm[GP+173] = (g(mm, GP+173) - 1) & 255
    elif kind == "rearm":
        evs, r = drive(0xa024, dict(base), mem, env); mm[GP+173] = 25; mm[GP+172] = (((g(mm, GP+354) ^ 1) if g(mm, B8202) else 0) & 1) if cb4 else 0
    elif kind == "arm": evs, r = drive(0xa02e, dict(base), mem, env); mm[GP+174] = 1; exp = [("timer", 0x9fb2, 0, 5000, 0)]
    else:
        evs, r = drive(0xa04a, dict(base), mem, env)
        if g(mm, GP+174): mm[GP+174] = 1; exp = [("timer", 0x9fb2, 0, 5000, 0)]
    if kind in ("read", "write") or kind not in ("status",):
        pass
    assert evs == exp, (kind, evs, exp)
    for a in list(range(REC, REC+8)) + list(range(GP+160, GP+360)) + list(range(0x40003000, 0x4000300c)): assert mem.get(a, 0) == mm.get(a, 0), (kind, hex(a))
    kinds.add(kind); n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
