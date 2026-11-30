import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
TBL = 0x2000c038; CFG = 0x20500000
COPY = 0xe04c; VAL = 0x82d2; G81AA = 0x81aa; FWD = 0x14d2e
PADDR = {PROV + 76: COPY}
STOPS = set(PADDR.values()) | {VAL, G81AA, FWD}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem, v82, g1):
    evs = []
    csr = {}
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=4000, csr=csr)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2")]
        ret = 0
        if pc == COPY:
            for j in range(a[2]):
                mem[a[0] + j] = mem.get(a[1] + j, 0)
        elif pc == VAL: ret = v82
        elif pc == G81AA: evs.append("g81aa"); ret = g1
        elif pc == FWD: evs.append(("forward", g(mem, a[0], 6)))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(104)
n = 0
paths = set()
for _ in range(100000):
    mem = dict(PADDR)
    put(mem, GP + 84, CFG, 4)
    for i in range(12):
        mem[CFG + i] = random.randrange(256)
    mem[CFG + 4] = random.choice([0, 8, random.randrange(256)])
    for i in range(32):
        for k in range(12):
            mem[TBL + 12 * i + k] = random.randrange(256)
        put(mem, TBL + 12 * i, 0, 2)
    occ = random.randrange(32)
    rec = TBL + 12 * occ
    typ = random.choice([2, 5, random.randrange(2, 65536)])   # != 1
    put(mem, rec, typ, 2)
    v82 = 0
    g1 = random.choice([0, 1, 1])
    c4 = mem[CFG + 4]
    exp = []
    if c4 & 8:
        paths.add("disabled")
    else:
        exp.append("g81aa")
        if g1 == 0:
            paths.add("nolink")
        else:
            paths.add("forward")
            exp.append(("forward", g(mem, rec, 6)))
    evs = drive(0x12c58, {"sp": SP, "gp": GP, "ra": DONE}, mem, v82, g1)
    assert evs == exp, (c4, g1, evs, exp)
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
