import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; PROV = 0x40000; SP = 0x30000000
BFEC, BFDC = 0x2000bfec, 0x2000bfdc
BFC8, BFCC, BFD0, BFD2, BFD3 = 0x2000bfc8, 0x2000bfcc, 0x2000bfd0, 0x2000bfd2, 0x2000bfd3
PKT = 0x20940000; T92 = 0x20911000; CMD = 0x20960000
VAL838E, SCAN, OTHERLEN, C2OTH, C4OTH = 0x838e, 0x11356, 0x11ec0, 0x11e3e, 0x11e78
P60, P108, P104, P300, P88, P92 = 0xe03c, 0xe16c, 0xe068, 0xe12c, 0xe058, 0xe05c
PF = {60: P60, 108: P108, 104: P104, 300: P300, 88: P88, 92: P92}
PADDR = {PROV + k: v for k, v in PF.items()}
STOPS = set(PADDR.values()) | {VAL838E, SCAN, OTHERLEN, C2OTH, C4OTH}
TERM = {OTHERLEN: "otherlen", C2OTH: "c2oth", C4OTH: "c4oth"}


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
        if pc in TERM:
            return evs, TERM[pc]
        a = [r[x] for x in ("a0", "a1", "a2")]
        ret = 0
        if pc == P60: ret = next(it)
        elif pc == VAL838E: ret = 0
        elif pc == SCAN: evs.append(("scan", a[0]))
        elif pc == P88: evs.append(("p88", a[0], a[1], a[2]))
        elif pc == P92: evs.append(("p92", a[0], a[1]))
        elif pc == P108: ret = PKT
        elif pc == P104: evs.append(("free", a[0]))
        elif pc == P300: evs.append(("p300", a[0], a[1]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(85)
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
    mem[PKT + 10] = random.choice([7, 7, random.randrange(256)])
    put(mem, PKT + 12, CMD, 4)
    cb = [random.randrange(256) for _ in range(12)]
    if random.random() < 0.5:
        cb[0] = 7; cb[1] = 7; cb[6] = 1
        cb[2] = random.choice([112, 112, random.randrange(256)])
        cb[3] = random.choice([7, 7, random.randrange(256)])
        cb[4] = random.choice([244, 244, random.randrange(256)])
        cb[5] = random.choice([2, 2, random.randrange(256)])
    for i, b in enumerate(cb):
        mem[CMD + i] = b
    put(mem, BFDC, 0x20950000, 4)
    mem[BFC8] = random.randrange(256)
    mem[BFD3] = random.choice([0, 0, 1]); mem[BFD2] = random.choice([0, 0, 1])
    slot = BFEC + 12 * next(i for i in range(3) if handles[i] == handles[idx])
    key = [mem[slot + 4 + t] for t in range(3)]
    idv = ((key[0] << 24) | (key[1] << 16) | (key[2] << 8)) & 0xffffffff
    stored = random.choice([idv, random.randrange(1 << 32)])
    put(mem, BFCC, stored, 4)
    busy0, conf0 = mem[BFD3], mem[BFD2]
    p60seq = [1, 0, 0, 0, 0, 0, 0, 0, 0, 1]      # reach 0x11d7c via BLE-M3 no-match
    pt = mem[PKT + 10]
    exp = []
    outcome = "ret"
    w = {BFCC: g(mem, BFCC, 4), BFD0: g(mem, BFD0, 2), BFD2: conf0, BFD3: busy0}
    if pt != 7:
        outcome = "otherlen"
    elif not (cb[0] == 7 and cb[1] == 7 and cb[6] == 1):
        outcome = "ret"
    elif cb[2] != 112:
        outcome = "c2oth"
    elif cb[3] != 7:
        outcome = "ret"
    elif cb[4] != 244 or cb[5] != 2:
        outcome = "c4oth"
    else:
        if idv != 0:
            if busy0 == 0:
                w[BFD3] = 1; w[BFCC] = idv; w[BFD0] = 0; w[BFD2] = 0
                exp += [("p88", mem[BFC8], 1, 480), ("p88", mem[BFC8], 2, 640)]
            elif stored == idv and conf0 == 0:
                w[BFD2] = 1
                exp += [("scan", 0), ("p92", mem[BFC8], 1), ("p88", mem[BFC8], 2, 640)]
            else:
                exp.append(("p88", mem[BFC8], 2, 640))
    paths.add(outcome if outcome != "ret" else "cmd")
    if outcome == "ret":
        exp += [("p300", PKT + 8, 27), ("free", PKT)]
    evs, oc = drive(0x119c8, {"a0": 0, "a1": 0x8000, "sp": SP, "gp": GP, "ra": DONE}, mem, p60seq)
    assert oc == outcome and evs == exp, (pt, cb[:7], oc, outcome, evs, exp)
    got = {a: g(mem, a, 4 if a == BFCC else 2 if a == BFD0 else 1) for a in w}
    assert got == w, [(hex(a), w[a], got[a]) for a in w if got[a] != w[a]]
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
