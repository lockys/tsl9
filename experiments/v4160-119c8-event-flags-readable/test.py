import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; PROV = 0x40000; SP = 0x30000000
BFDC, BFE0, BFE1, BFE2, BFE3 = 0x2000bfdc, 0x2000bfe0, 0x2000bfe1, 0x2000bfe2, 0x2000bfe3
CLEAN, REQ, TIMER, SCAN = 0x10d60, 0x10e82, 0x9124, 0x10dcc
PF = {436: 0xe1b4, 88: 0xe058, 92: 0xe05c, 412: 0xe19c, 444: 0xe1bc, 380: 0xe17c, 432: 0xe1b0}
PADDR = {PROV + k: v for k, v in PF.items()}
STOPS = set(PADDR.values()) | {CLEAN, REQ, TIMER, SCAN}


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem, r436):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return evs, r
        a = [r[x] for x in ("a0", "a1", "a2", "a3")]
        rev = {v: off for off, v in PF.items()}
        ret = 0
        if pc in rev:
            off = rev[pc]
            if off == 436: evs.append(("p436", a[0], a[1], a[2])); ret = r436
            elif off == 88: evs.append(("p88", a[0], a[1], a[2]))
            elif off == 92: evs.append(("p92", a[0], a[1]))
            elif off == 412: evs.append(("p412", a[0], a[1]))
            elif off == 444: evs.append(("p444", a[0], a[1], a[2], a[3]))
            elif off == 380: evs.append(("p380", a[0]))
            elif off == 432: evs.append(("p432", a[0], a[1], a[2]))
        elif pc == CLEAN: evs.append(("cleanup",))
        elif pc == REQ: evs.append(("request", a[0]))
        elif pc == TIMER: evs.append(("timer", a[0], a[1], a[2], a[3]))
        else: evs.append(("scan",))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(77)
n = 0
paths = set()
for _ in range(200000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    cur = random.choice([0, 0x20930000])
    put(mem, BFDC, cur, 4)
    mem[BFE1] = random.choice([0, 1])
    mem[BFE2] = random.randrange(256)
    mem[BFE0] = random.choice([0, 1])
    a0 = random.randrange(1 << 20)
    flags = random.choice([0, 2, 4, 8, 16, 1, 6, 0x1e, 0x1f, random.randrange(0x8000)]) & 0x7fff
    r436 = random.choice([0, 1])
    exp = []
    ret = None
    w_bfe0 = mem[BFE0]
    if flags & 2:
        paths.add("b2")
        exp.append(("p436", 3, 1, 0))
        if r436:
            exp.append(("p88", a0, 2, 1600))
        else:
            exp.append(("p92", a0, 2))
        ret = flags ^ 2
    elif flags & 4:
        paths.add("b4")
        exp.append(("p412", a0, flags))
        ret = flags ^ 4
    elif flags & 8:
        paths.add("b8")
        if mem[BFE1]:
            exp.append(("p444", 1, 0, mem[BFE2], BFE3))
        ret = flags ^ 8
    elif flags & 16:
        paths.add("b16")
        exp.append(("p380", 0xffff))
        if cur:
            exp += [("cleanup",), ("request", 3), ("timer", 0x9508, 0, 100, 0)]
        w_bfe0 = 0
        exp.append(("scan",))
        ret = flags ^ 16
    elif flags & 1:
        paths.add("b1")
        exp.append(("p432", a0, 0x1a668, 0x1a674))
        ret = flags ^ 1
    else:
        paths.add("none")
        ret = 0
    evs, r = drive(0x119c8, {"a0": a0, "a1": flags, "sp": SP, "gp": GP, "ra": DONE}, mem, r436)
    assert evs == exp, (hex(flags), evs, exp)
    assert r["a0"] == ret, (hex(flags), r["a0"], ret)
    assert mem[BFE0] == w_bfe0
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
