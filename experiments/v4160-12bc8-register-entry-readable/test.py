import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
TBL = 0x2000c038; SRC = 0x20940000
COPY = 0xe04c
PADDR = {PROV + 76: COPY}
STOPS = set(PADDR.values())


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=3000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2")]
        evs.append(("copy", a[0], a[1], a[2]))
        for j in range(a[2]):
            mem[a[0] + j] = mem.get(a[1] + j, 0)
        regs = dict(r, a0=0)
        pc = r["ra"]


random.seed(101)
n = 0
paths = set()
for _ in range(80000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    for i in range(8):
        mem[SRC + i] = random.randrange(256)
    # pre-fill table: random number of occupied slots at the front (or scattered)
    occupied = [random.random() < 0.3 for _ in range(32)]
    if random.random() < 0.1:
        occupied = [True] * 32
    for i in range(32):
        for k in range(12):
            mem[TBL + 12 * i + k] = random.randrange(256)
        put(mem, TBL + 12 * i, (random.randrange(1, 65536) if occupied[i] else 0), 2)
    handle = random.randrange(1, 65536)
    count = random.choice([0, 1, 4, 8])
    flag = random.randrange(256)
    free = next((i for i in range(32) if not occupied[i]), None)
    snap = {TBL + 12 * i + k: mem[TBL + 12 * i + k] for i in range(32) for k in range(12)}
    w = dict(snap)
    exp = []
    if free is not None:
        paths.add("reg")
        rec = TBL + 12 * free
        put(w, rec, handle, 2)
        w[rec + 2] = count
        exp.append(("copy", rec + 3, SRC, count))
        for j in range(count):
            w[rec + 3 + j] = mem[SRC + j]
        w[rec + 11] = flag
    else:
        paths.add("full")
    evs = drive(0x12bc8, {"a0": handle, "a1": SRC, "a2": count, "a3": flag, "sp": SP, "gp": GP, "ra": DONE}, mem)
    assert evs == exp, (free, evs, exp)
    got = {a: mem[a] for a in snap}
    assert got == w, (free, [(hex(a), w[a], got[a]) for a in snap if got[a] != w[a]][:4])
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
