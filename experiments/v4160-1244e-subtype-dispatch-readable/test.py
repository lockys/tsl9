import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; PROV = 0x40000; SP = 0x30000000
BFEC = 0x2000bfec
PKT = 0x20940000
H1, H9, H11, HSM, MANAGE = 0x1227e, 0x12468, 0x121bc, 0x11a40, 0x10eb2
PF = {108: 0xe16c, 104: 0xe068, 300: 0xe12c}
PADDR = {PROV + k: v for k, v in PF.items()}
STOPS = set(PADDR.values()) | {H1, H9, H11, HSM, MANAGE}
HANDLERS = {H1: "cmd1", H9: "cmd9", H11: "cmd11", HSM: "strmatch"}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem, pkt):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return evs, r
        if pc in HANDLERS:
            evs.append((HANDLERS[pc], r["s3"]))
            return evs, r               # terminal: handler body is a separate batch
        if pc == MANAGE:
            evs.append(("manage", r["a0"], r["a1"]))
            regs = dict(r, a0=0); pc = r["ra"]; continue
        a = [r[x] for x in ("a0", "a1")]
        rev = {v: off for off, v in PF.items()}
        off = rev[pc]
        ret = 0
        if off == 108: evs.append(("alloc",)); ret = pkt
        elif off == 104: evs.append(("free", a[0]))
        else: evs.append(("p300", a[0], a[1]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(79)
n = 0
subs = set()
for _ in range(200000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    handles = [random.randrange(65535) for _ in range(3)]
    for i in range(3):
        put(mem, BFEC + 12 * i + 2, handles[i], 2)
    idx = random.randrange(3)
    for i in range(12):
        mem[PKT + i] = random.randrange(256)
    mem[PKT] = 176
    put(mem, PKT + 2, handles[idx], 2)          # ensure slot `idx` matches
    pt = random.choice([1, 9, 11, 19, 27, 29, 0, 2, 50, 200, random.randrange(256)])
    mem[PKT + 4] = pt
    subs.add(pt)
    flags = random.randrange(0x8000) | 0x8000
    exp = []
    exp.append(("alloc",))
    # first matching slot index (handles may collide; model must use the real first match)
    real_idx = next(i for i in range(3) if handles[i] == handles[idx])
    if pt == 1: exp.append(("cmd1", real_idx))
    elif pt == 9: exp.append(("cmd9", real_idx))
    elif pt == 11: exp.append(("cmd11", real_idx))
    elif pt in (27, 29): exp.append(("strmatch", real_idx))
    elif pt == 19:
        exp.append(("manage", real_idx, 1))
        exp.append(("p300", PKT + 8, pt))
        exp.append(("free", PKT))
    else:
        exp.append(("p300", PKT + 8, pt))
        exp.append(("free", PKT))
    evs, r = drive(0x119c8, {"a0": 0, "a1": flags, "sp": SP, "gp": GP, "ra": DONE}, mem, PKT)
    assert evs == exp, (pt, evs, exp)
    n += 1
res = {"cases": n, "subtypes": sorted(subs)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
