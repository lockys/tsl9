import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; T = 0x2000be08
OFF = {72: "fill", 128: "reg", 104: "free", 80: "now", 92: "disarm", 556: "periodic", 88: "oneshot"}
ADDR = {nm: 0x4c000 + 0x10*i for i, nm in enumerate(OFF.values())}
CBS = [0x4d000 + 0x10*i for i in range(6)]
NAMES = {a: nm for nm, a in ADDR.items()} | {a: "cb" for a in CBS}
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def base():
    mem = {}
    for off, nm in OFF.items(): put(mem, 0x40000+off, ADDR[nm], 4)
    return mem
def table(mem, tb):
    for i, (rep, cb, arg) in enumerate(tb):
        put(mem, T+12*i, rep, 1); put(mem, T+12*i+4, cb, 4); put(mem, T+12*i+8, arg, 4)
def rtable(mem): return [(g(mem, T+12*i), g(mem, T+12*i+4, 4), g(mem, T+12*i+8, 4)) for i in range(15)]
def drive(pc, regs, mem, ans):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *NAMES}, limit=4000)
        if pc == DONE: return evs, r
        nm = NAMES[pc]; a = [r[x] for x in ("a0", "a1", "a2")]
        evs.append((nm, *a[:{"fill": 3, "reg": 1, "free": 1, "now": 2, "disarm": 2, "periodic": 3, "oneshot": 3, "cb": 1}[nm]]))
        regs = dict(r, a0=ans.get(nm, 0)); pc = r["ra"]
random.seed(15); n = 0
def rtb():
    return [(random.choice([0, 1]), random.choice([0, 0, random.choice(CBS)]), random.choice([0, random.getrandbits(32)])) for _ in range(15)]
for _ in range(5000):
    kind = random.choice(["tick", "init", "cancel", "start", "start"])
    mem = base(); tb = rtb(); table(mem, tb); ch = random.randrange(256); mem[GP+166] = ch
    base_regs = {"sp": 0x30000000, "gp": GP, "ra": DONE}
    if kind == "init":
        rid = random.getrandbits(8)
        evs, r = drive(0x907a, dict(base_regs), mem, {"reg": rid})
        assert evs[0] == ("fill", T, 0, 180) and evs[1] == ("reg", 0x901a) and len(evs) == 2
        assert mem[GP+166] == rid
    elif kind == "tick":
        mask = random.choice([random.getrandbits(32), 1 << random.randrange(16), 0, 0x8000])
        evs, r = drive(0x901a, dict(base_regs, a1=mask), mem, {})
        exp = []; ret = 0; t2 = list(tb)
        for i in range(15):
            if (mask >> i) & 1 if mask < 0x80000000 else ((mask - (1 << 32)) >> i) & 1:
                rep, cb, arg = t2[i]
                if cb:
                    if rep == 0: t2[i] = (rep, 0, 0)
                    exp.append(("cb", arg))
                ret = ((1 << i) ^ mask) & 0xffff; break
        assert evs == exp and r["a0"] == ret and rtable(mem) == t2, (hex(mask), evs, exp)
    elif kind == "cancel":
        cb = random.choice(CBS + [0x99999])
        evs, r = drive(0x90b0, dict(base_regs, a0=cb), mem, {"disarm": 77})
        idx = next((i for i in range(15) if tb[i][1] == cb), None); t2 = list(tb); exp = []
        if idx is None: ret = 1
        else:
            if tb[idx][2]: exp.append(("free", tb[idx][2]))
            t2[idx] = (tb[idx][0], 0, 0); exp.append(("disarm", ch, 1 << idx)); ret = 77
        assert evs == exp and r["a0"] == ret and rtable(mem) == t2
    else:
        cb = random.choice(CBS + [0x99999]); rep = random.choice([0, 1, 7]); iv = random.choice([0, 0, 1, 625, random.randrange(0, 100000), random.getrandbits(32) >> 12]); arg = random.choice([0, random.getrandbits(32)])
        ans = {"oneshot": random.choice([0, 3]), "now": 11, "periodic": 22}
        evs, r = drive(0x9124, dict(base_regs, a0=cb, a1=rep, a2=iv, a3=arg), mem, ans)
        t2 = list(tb); exp = []; free_i = next((i for i in range(15) if tb[i][1] == 0), None); ex_i = next((i for i in range(15) if tb[i][1] == cb), None)
        def arm(i):
            ticks = (iv * 1000 & M) // 625
            if rep & 0xff: exp.append(("periodic", ch, 1 << i, ticks)); return 22
            exp.append(("oneshot", ch, 1 << i, ticks)); return int(ans["oneshot"] == 0)
        if iv == 0 and free_i is not None:
            t2[free_i] = (0, cb, arg); exp.append(("now", ch, 1 << free_i)); ret = 11
        elif ex_i is not None:
            if tb[ex_i][2]: exp.append(("free", tb[ex_i][2]))
            t2[ex_i] = (rep & 0xff, tb[ex_i][1], arg); ret = arm(ex_i)
        elif free_i is not None:
            t2[free_i] = (rep & 0xff, cb, arg); ret = arm(free_i)
        else: ret = 1
        exp = [e if e[0] != "periodic" and e[0] != "oneshot" else e for e in exp]
        got = [(e[0], *e[1:]) for e in evs]
        assert got == exp and r["a0"] == ret and rtable(mem) == t2, (kind, iv, rep, evs, exp)
    n += 1
res = {"cases": n}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
