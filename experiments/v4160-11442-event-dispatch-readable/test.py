import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; PROV = 0x40000; SP = 0x30000000
BFC8, BFC9, BFCC, BFD0, BFD2, BFD3 = 0x2000bfc8, 0x2000bfc9, 0x2000bfcc, 0x2000bfd0, 0x2000bfd2, 0x2000bfd3
SCAN, P13CDC = 0x11356, 0x13cdc
P88 = 0xe058
PADDR = {PROV + 88: P88}
STOPS = set(PADDR.values()) | {SCAN, P13CDC}
WATCH = [0x2000bfc8 + i for i in range(12)]


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return evs, r
        a = [r[x] for x in ("a0", "a1", "a2")]
        if pc == SCAN: evs.append(("scan", a[0]))
        elif pc == P13CDC: evs.append(("p13cdc", a[0], a[1]))
        else: evs.append(("p88", a[0], a[1], a[2]))
        regs = dict(r, a0=0)
        pc = r["ra"]


random.seed(73)
n = 0
paths = set()
for _ in range(200000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    for i in range(12):
        mem[0x2000bfc8 + i] = random.randrange(256)
    snap = {a: mem[a] for a in WATCH}
    w = dict(snap)
    entry = random.choice([0x11442, 0x11442, 0x114e2])
    exp = []
    ret = None
    if entry == 0x11442:
        a0 = random.randrange(1 << 20)
        bits = random.choice([0, 1, 2, 3, 4, 8, 16, 7, 0x1f, 0x18, random.randrange(256)])
        regs = {"a0": a0, "a1": bits, "sp": SP, "gp": GP, "ra": DONE}
        if bits & 2:
            paths.add("b2"); exp.append(("scan", 1)); w[BFD3] = 0; ret = bits ^ 2
        elif bits & 1:
            paths.add("b1"); exp.append(("scan", 0)); ret = bits ^ 1
        elif bits & 16:
            paths.add("b16"); exp.append(("p13cdc", BFCC, 7)); ret = bits ^ 16
        elif bits & 8:
            paths.add("b8"); exp.append(("p13cdc", BFCC, 6)); exp.append(("p88", a0, 4, 2)); ret = bits ^ 8
        elif bits & 4:
            paths.add("b4"); w[BFC9] = 0; w[BFD3] = 0; ret = bits ^ 4
        else:
            paths.add("none0"); ret = 0
    else:
        a0 = random.choice([0, 0, random.randrange(1, 1 << 24)])
        a1 = random.randrange(65536); a2 = random.randrange(256)
        regs = {"a0": a0, "a1": a1, "a2": a2, "sp": SP, "gp": GP, "ra": DONE}
        if a0:
            paths.add("store")
            w[BFD3] = 1
            put(w, BFCC, a0, 4); put(w, BFD0, a1, 2); w[BFD2] = a2 & 255
            exp.append(("scan", 0))
        else:
            paths.add("nostore")
        exp.append(("p88", mem[BFC8], 2, 480))
    evs, r = drive(entry, regs, mem)
    assert evs == exp, (hex(entry), evs, exp)
    if ret is not None:
        assert r["a0"] == ret, (hex(entry), r["a0"], ret)
    got = {a: mem.get(a, 0) for a in WATCH}
    assert got == w, (hex(entry), [(hex(a), w[a], got[a]) for a in WATCH if got[a] != w.get(a, 0)])
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
