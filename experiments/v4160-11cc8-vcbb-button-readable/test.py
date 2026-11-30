import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; PROV = 0x40000; SP = 0x30000000
BFEC, BFDC = 0x2000bfec, 0x2000bfdc
BFC8, BFCC, BFD0, BFD2, BFD3 = 0x2000bfc8, 0x2000bfcc, 0x2000bfd0, 0x2000bfd2, 0x2000bfd3
PKT = 0x20940000; T92 = 0x20911000; CMD = 0x20960000
VAL838E, SCAN, MORE, OTHER = 0x838e, 0x11356, 0x11d26, 0x11dce
P60, P108, P104, P300, P88, P92 = 0xe03c, 0xe16c, 0xe068, 0xe12c, 0xe058, 0xe05c
PF = {60: P60, 108: P108, 104: P104, 300: P300, 88: P88, 92: P92}
PADDR = {PROV + k: v for k, v in PF.items()}
STOPS = set(PADDR.values()) | {VAL838E, SCAN, MORE, OTHER}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem, p60seq):
    evs = []
    it = iter(p60seq)
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=4000)
        if pc == DONE:
            return evs, "ret"
        if pc == MORE: evs.append(("more",)); return evs, "more"
        if pc == OTHER: evs.append(("other",)); return evs, "other"
        a = [r[x] for x in ("a0", "a1", "a2")]
        ret = 0
        if pc == P60: evs.append(("p60", a[0], a[1], a[2])); ret = next(it)
        elif pc == VAL838E: evs.append(("v838e",)); ret = 0
        elif pc == SCAN: evs.append(("scan", a[0]))
        elif pc == P88: evs.append(("p88", a[0], a[1], a[2]))
        elif pc == P92: evs.append(("p92", a[0], a[1]))
        elif pc == P108: evs.append(("alloc",)); ret = PKT
        elif pc == P104: evs.append(("free", a[0]))
        elif pc == P300: evs.append(("p300", a[0], a[1]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(83)
n = 0
paths = set()
for _ in range(200000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    put(mem, GP + 92, T92, 4)
    handles = [random.randrange(65535) for _ in range(3)]
    for i in range(3):
        put(mem, BFEC + 12 * i + 2, handles[i], 2)
        for k in range(4, 10):
            mem[BFEC + 12 * i + k] = random.randrange(256)
    idx = random.randrange(3)
    for i in range(129):
        mem[T92 + i] = random.randrange(256)
    for i in range(16):
        mem[PKT + i] = random.randrange(256)
    mem[PKT] = 176
    put(mem, PKT + 2, handles[idx], 2)
    mem[PKT + 4] = 27
    mem[PKT + 10] = random.choice([8, 8, random.randrange(256)])
    put(mem, PKT + 12, CMD, 4)
    cb = [random.randrange(256) for _ in range(12)]
    if random.random() < 0.5:
        for t in (1, 3, 4, 5, 6, 7):
            cb[t] = 0
    for i, b in enumerate(cb):
        mem[CMD + i] = b
    put(mem, BFDC, 0x20950000, 4)
    mem[BFC8] = random.randrange(256)
    mem[BFD3] = random.choice([0, 0, 1]); mem[BFD2] = random.choice([0, 0, 1])
    slot = BFEC + 12 * next(i for i in range(3) if handles[i] == handles[idx])
    key = [mem[slot + 4 + t] for t in range(2)]
    idv = ((key[0] << 24) | (key[1] << 16) | (cb[0] << 8) | cb[2]) & 0xffffffff
    stored = random.choice([idv, random.randrange(1 << 32)])
    put(mem, BFCC, stored, 4)
    busy0, conf0 = mem[BFD3], mem[BFD2]
    bt = random.choice([0, 1, 1])
    p60seq = [1, 0, 0, 0, 0, bt]
    rec = T92
    exp = [("alloc",), ("p60", rec + 3, slot + 4, 6), ("v838e",), ("p60", 0x1a5a8, rec + 9, 4),
           ("p60", 0x1a5b0, rec + 9, 7), ("p60", 0x1a5b8, rec + 9, 19), ("p60", 0x1a5cc, rec + 9, 5),
           ("p60", 0x1a5d4, rec + 9, 11)]
    outcome = "ret"
    w = {BFCC: g(mem, BFCC, 4), BFD0: g(mem, BFD0, 2), BFD2: conf0, BFD3: busy0}
    if bt == 0:
        paths.add("more"); outcome = "more"; exp.append(("more",))
    elif mem[PKT + 10] != 8:
        paths.add("other"); outcome = "other"; exp.append(("other",))
    else:
        resv = cb[1] | cb[3] | cb[4] | cb[5] | cb[6] | cb[7]
        if resv == 0 and idv != 0:
            if busy0 == 0:
                paths.add("new")
                w[BFD3] = 1; w[BFCC] = idv; w[BFD0] = 0; w[BFD2] = 0
                exp += [("p88", mem[BFC8], 1, 480), ("p88", mem[BFC8], 2, 640)]
            elif stored == idv and conf0 == 0:
                paths.add("confirm")
                w[BFD2] = 1
                exp += [("scan", 0), ("p92", mem[BFC8], 1), ("p88", mem[BFC8], 2, 640)]
            else:
                paths.add("dup"); exp.append(("p88", mem[BFC8], 2, 640))
        else:
            paths.add("reject")
    if outcome == "ret":
        exp += [("p300", PKT + 8, 27), ("free", PKT)]
    evs, oc = drive(0x119c8, {"a0": 0, "a1": 0x8000, "sp": SP, "gp": GP, "ra": DONE}, mem, p60seq)
    assert oc == outcome and evs == exp, (bt, oc, outcome, evs, exp)
    got = {a: g(mem, a, 4 if a == BFCC else 2 if a == BFD0 else 1) for a in w}
    assert got == w, (bt, [(hex(a), w[a], got[a]) for a in w if got[a] != w[a]])
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
