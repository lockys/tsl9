import random, json, pathlib, sys, re
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; PROV = 0x40000; SP = 0x30000000
BFEC, BFDC = 0x2000bfec, 0x2000bfdc
BFC8, BFCC, BFD0, BFD2, BFD3 = 0x2000bfc8, 0x2000bfcc, 0x2000bfd0, 0x2000bfd2, 0x2000bfd3
PKT = 0x20940000; T92 = 0x20911000; CMD = 0x20960000
VAL838E, SCAN, INSTA = 0x838e, 0x11356, 0x11bfe
P60, P380, P108, P104, P300, P88 = 0xe03c, 0xe17c, 0xe16c, 0xe068, 0xe12c, 0xe058
PF = {60: P60, 380: P380, 108: P108, 104: P104, 300: P300, 88: P88}
PADDR = {PROV + k: v for k, v in PF.items()}
STOPS = set(PADDR.values()) | {VAL838E, SCAN, INSTA}
src = (here / "kremote_cmd.c").read_text()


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
        if pc == INSTA: evs.append(("insta",)); return evs, "insta"
        a = [r[x] for x in ("a0", "a1", "a2")]
        ret = 0
        if pc == P60: evs.append(("p60", a[0], a[1], a[2])); ret = next(it)
        elif pc == VAL838E: evs.append(("v838e",)); ret = 0
        elif pc == SCAN: evs.append(("scan", a[0]))
        elif pc == P88: evs.append(("p88", a[0], a[1], a[2]))
        elif pc == P380: evs.append(("p380", a[0]))
        elif pc == P108: evs.append(("alloc",)); ret = PKT
        elif pc == P104: evs.append(("free", a[0]))
        elif pc == P300: evs.append(("p300", a[0], a[1]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


CMDHDR = [0xfc, 0xef, 0xfe, 0x86, 0x00, 0x03, 0x01]
random.seed(81)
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
    mem[PKT + 10] = random.choice([9, 9, random.randrange(256)])
    put(mem, PKT + 12, CMD, 4)
    cb = [random.randrange(256) for _ in range(12)]
    if random.random() < 0.6:
        cb[0:7] = CMDHDR
    for i, b in enumerate(cb):
        mem[CMD + i] = b
    put(mem, BFDC, 0x20950000, 4)       # cur != 0 so strmatch no-match path wouldn't call p380 (not relevant here)
    for a in (BFC8, BFD3):
        mem[a] = random.randrange(256)
    mem[BFD3] = random.choice([0, 0, 1])
    put(mem, BFCC, random.randrange(1 << 32), 4)
    kr = random.choice([0, 0, 1])     # KRemote match (0=match)
    ins = random.choice([0, 1, 1])    # Insta360 match
    p60seq = [1, 0, kr, ins]          # strmatch rec0 match, khid match, KRemote, Insta360
    slot = BFEC + 12 * next(i for i in range(3) if handles[i] == handles[idx])
    key = [mem[slot + 4 + t] for t in range(6)]
    busy0 = mem[BFD3]
    exp = [("alloc",)]
    # strmatch: p60 rec0 match -> v838e -> khid match -> 0x11a96
    rec = T92
    exp.append(("p60", rec + 3, slot + 4, 6))
    exp.append(("v838e",))
    exp.append(("p60", 0x1a5a8, rec + 9, 4))
    # 0x11a96
    exp.append(("p60", 0x1a5b0, rec + 9, 7))
    outcome = "ret"
    w = {BFCC: g(mem, BFCC, 4), BFD0: g(mem, BFD0, 2), BFD2: mem.get(BFD2, 0), BFD3: busy0}
    if kr == 0:
        exp.append(("p60", 0x1a5b8, rec + 9, 19))
        if ins == 0:
            paths.add("insta"); outcome = "insta"; exp.append(("insta",))
        else:
            paths.add("kremote")
            ok = (mem[PKT + 10] == 9 and cb[0:7] == CMDHDR)
            if ok:
                idv = ((key[0] << 24) | (key[1] << 16) | (key[2] << 8) | ((cb[7] + cb[8]) & 255)) & 0xffffffff
                if idv != 0:
                    if busy0 == 0:
                        exp.append(("scan", 0))
                        w[BFD3] = cb[6]; w[BFCC] = idv; w[BFD0] = 0; w[BFD2] = 0
                    exp.append(("p88", mem[BFC8], 2, 480))
    else:
        paths.add("notkremote")
    if outcome == "ret":
        exp.append(("p300", PKT + 8, 27))
        exp.append(("free", PKT))
    evs, oc = drive(0x119c8, {"a0": 0, "a1": 0x8000, "sp": SP, "gp": GP, "ra": DONE}, mem, p60seq)
    assert oc == outcome and evs == exp, (kr, ins, oc, outcome, evs, exp)
    got = {a: g(mem, a, 4 if a == BFCC else 2 if a == BFD0 else 1) for a in w}
    assert got == w, (kr, [(hex(a), w[a], got[a]) for a in w if got[a] != w[a]])
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
