import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; PROV = 0x40000; SP = 0x30000000
BFEC, BFDC, BFD4, BFE0 = 0x2000bfec, 0x2000bfdc, 0x2000bfd4, 0x2000bfe0
F = 0x20920000; CUR = 0x20930000
IMG = (here.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
ROMT = 0x1a548
AGG, MANAGE, CLEAN, REQ, TIMER, SCAN = 0x110f8, 0x10eb2, 0x10d60, 0x10e82, 0x9124, 0x10dcc
PF = {92: 0xe05c, 88: 0xe058, 76: 0xe04c, 72: 0xe048, 232: 0xe0e8, 380: 0xe17c}
PADDR = {PROV + k: v for k, v in PF.items()}
STOPS = set(PADDR.values()) | {AGG, MANAGE, CLEAN, REQ, TIMER, SCAN}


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
        a = [r[x] for x in ("a0", "a1", "a2", "a3")]
        rev = {v: off for off, v in PF.items()}
        if pc in rev:
            off = rev[pc]
            if off == 92: evs.append(("p92", a[0], a[1]))
            elif off == 88: evs.append(("p88", a[0], a[1], a[2]))
            elif off == 76: evs.append(("p76", a[0], a[1], a[2]))
            elif off == 72: evs.append(("p72", a[0], a[1], a[2]))
            elif off == 232: evs.append(("p232", a[0], a[1], a[2], a[3]))
            elif off == 380: evs.append(("p380", a[0]))
        elif pc == AGG: evs.append(("agg",))
        elif pc == MANAGE: evs.append(("manage", a[0], a[1]))
        elif pc == CLEAN: evs.append(("cleanup",))
        elif pc == REQ: evs.append(("request", a[0]))
        elif pc == TIMER: evs.append(("timer", a[0], a[1], a[2], a[3]))
        else: evs.append(("scan",))
        regs = dict(r, a0=0)
        pc = r["ra"]


random.seed(76)
n = 0
paths = set()
for _ in range(150000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    for i in range(68):
        mem[ROMT + i] = IMG[ROMT - 0x8000 + i]
    hb = random.randrange(256); mem[BFD4] = hb
    mem[BFE0] = random.choice([0, 1])
    handles = [random.choice([0xfffe, random.randrange(65535)]) for _ in range(3)]
    for i in range(3):
        put(mem, BFEC + 12 * i + 2, handles[i], 2)
        mem[BFEC + 12 * i] = random.randrange(256)
        mem[BFEC + 12 * i + 1] = random.randrange(256)
        for k in range(4, 10):
            mem[BFEC + 12 * i + k] = random.randrange(256)
        mem[BFEC + 12 * i + 10] = random.randrange(256)
    cur = random.choice([0, CUR])
    put(mem, BFDC, cur, 4)
    if cur:
        for i in range(40):
            mem[CUR + i] = random.randrange(256)
    for i in range(12):
        mem[F + i] = random.randrange(256)
    typ = random.choice([5, 5, 6, 6])
    mem[F + 2] = typ
    mem[F + 1] = random.choice([0, 0, 1])
    snapslots = {BFEC + i: mem.get(BFEC + i, 0) for i in range(36)}
    w = dict(snapslots)
    fh5 = mem[F + 10] | (mem[F + 11] << 8)
    fh6 = mem[F + 4] | (mem[F + 5] << 8)
    exp = []
    cur32 = mem.get(CUR + 32, 0) if cur else None
    bfe0_final = mem[BFE0]
    if typ == 5:
        exp.append(("p92", hb, 16))
        if mem[F + 1] == 0:
            free = next((i for i in range(3) if handles[i] == 0xfffe), 3)
            if free > 2:
                paths.add("c5_nofree"); exp.append(("p380", fh5))
            else:
                slot = BFEC + 12 * free
                put(w, slot + 2, fh5, 2)
                exp.append(("p76", slot + 4, F + 4, 6))
                if cur:
                    cur32 = fh5 & 255
                    mem_cur32 = fh5
                exp.append(("agg",))
                if cur:
                    paths.add("c5_claim_cur")
                    exp.append(("p88", hb, 16, 0x1f40))
                    exp.append(("p232", fh5, 1, 0xffff, hb))
                else:
                    paths.add("c5_claim_nocur")
                    w[slot + 10] = 0
                    exp.append(("manage", free, 1))
        elif cur:
            paths.add("c5_active_cur")
            exp += [("cleanup",), ("request", 2), ("timer", 0x9508, 0, 100, 0)]
        else:
            paths.add("c5_active_nocur")
        bfe0_final = 0
        exp.append(("scan",))
    else:
        exp_fh = fh6
        idx = next((i for i in range(3) if handles[i] == fh6), None)
        if idx is None:
            paths.add("c6_nomatch")
        else:
            slot = BFEC + 12 * idx
            put(w, slot, 0xfffe0080, 4)
            w[slot + 10] = 0
            exp.append(("p72", slot + 4, 0, 6))
            if cur:
                paths.add("c6_cur"); exp += [("cleanup",), ("request", 2)]
            else:
                paths.add("c6_nocur"); exp.append(("agg",))
            exp.append(("scan",))
    evs = drive(0x11544, {"a0": F, "sp": SP, "gp": GP, "ra": DONE}, mem)
    assert evs == exp, (typ, mem[F + 1], cur != 0, evs, exp)
    got = {BFEC + i: mem.get(BFEC + i, 0) for i in range(36)}
    assert got == w, (typ, [(hex(a), w[a], got[a]) for a in w if got[a] != w[a]][:5])
    if typ == 5 and cur and mem[F + 1] == 0 and next((i for i in range(3) if handles[i] == 0xfffe), 3) <= 2:
        assert g(mem, CUR + 32, 2) == fh5
    if typ == 5:
        assert mem[BFE0] == 0
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
