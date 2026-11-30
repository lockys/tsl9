import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
TBL = 0x2000c038
COPY = 0xe04c; VAL = 0x82d2; SEND = 0x12a08
PADDR = {PROV + 76: COPY}
STOPS = set(PADDR.values()) | {VAL, SEND}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem):
    evs = []
    csr = {}
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=4000, csr=csr)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2")]
        if pc == COPY:
            for j in range(a[2]):
                mem[a[0] + j] = mem.get(a[1] + j, 0)
        elif pc == VAL: pass
        elif pc == SEND:
            evs.append(("send", tuple(mem.get(a[0] + j, 0) for j in range(12)))); return evs
        regs = dict(r, a0=0)
        pc = r["ra"]


random.seed(106)
n = 0
paths = set()
for _ in range(80000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    for i in range(32):
        for k in range(12):
            mem[TBL + 12 * i + k] = random.randrange(256)
        put(mem, TBL + 12 * i, 0, 2)
    occ = random.randrange(32)
    rec = TBL + 12 * occ
    put(mem, rec, 1, 2)
    mem[rec + 2] = 4; mem[rec + 3] = 181; mem[rec + 4] = 98; mem[rec + 5] = 90
    mem[rec + 6] = random.choice([85, 85, random.randrange(256)])
    recbytes = [mem[rec + k] for k in range(12)]
    exp = []
    if mem[rec + 6] == 85:
        paths.add("echo")
        out = list(recbytes)
        out[6] = 86
        out[11] = 0
        exp.append(("send", tuple(out)))
    else:
        paths.add("skip")
    evs = drive(0x12c58, {"sp": SP, "gp": GP, "ra": DONE}, mem)
    assert evs == exp, (mem[rec + 6], evs, exp)
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
