import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; PROV = 0x40000; SP = 0x30000000
BFEC = 0x2000bfec
PKT = 0x20940000
MANAGE = 0x10eb2
P108, P104, P300 = 0xe16c, 0xe068, 0xe12c
PF = {108: P108, 104: P104, 300: P300}
PADDR = {PROV + k: v for k, v in PF.items()}
STOPS = set(PADDR.values()) | {MANAGE}


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1")]
        ret = 0
        if pc == MANAGE: evs.append(("manage", a[0], a[1]))
        elif pc == P108: ret = PKT
        elif pc == P104: evs.append(("free", a[0]))
        elif pc == P300: evs.append(("p300", a[0], a[1]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(87)
n = 0
paths = set()
for _ in range(120000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    handles = [random.randrange(65535) for _ in range(3)]
    for i in range(3):
        put(mem, BFEC + 12 * i + 2, handles[i], 2)
    idx = random.randrange(3)
    for i in range(16):
        mem[PKT + i] = random.randrange(256)
    mem[PKT] = 176
    put(mem, PKT + 2, handles[idx], 2)
    mem[PKT + 4] = 1
    mem[PKT + 8] = random.choice([18, 18, random.randrange(256)])
    real_idx = next(i for i in range(3) if handles[i] == handles[idx])
    exp = []
    if mem[PKT + 8] == 18:
        paths.add("manage")
        exp.append(("manage", real_idx, 0))
    else:
        paths.add("skip")
    exp += [("p300", PKT + 8, 1), ("free", PKT)]
    evs = drive(0x119c8, {"a0": 0, "a1": 0x8000, "sp": SP, "gp": GP, "ra": DONE}, mem)
    assert evs == exp, (mem[PKT + 8], evs, exp)
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
