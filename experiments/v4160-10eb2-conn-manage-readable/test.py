import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; PROV = 0x40000; SP = 0x30000000
BFDC, BFD4, BFEC = 0x2000bfdc, 0x2000bfd4, 0x2000bfec
CUR = 0x20910000; T92 = 0x20911000
P60, P64, P76, P88, P92 = 0xe03c, 0xe040, 0xe04c, 0xe058, 0xe05c
X130D6, X10D60, X10E82, X10C7A, X9124 = 0x130d6, 0x10d60, 0x10e82, 0x10c7a, 0x9124
PADDR = {PROV + 60: P60, PROV + 64: P64, PROV + 76: P76, PROV + 88: P88, PROV + 92: P92}
STOPS = set(PADDR.values()) | {X130D6, X10D60, X10E82, X10C7A, X9124}
WATCH = [BFEC + i for i in range(36)] + [CUR + i for i in range(48)] + [T92 + i for i in range(129)]


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem, p60seq, p64seq):
    evs = []
    i60 = iter(p60seq); i64 = iter(p64seq)
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=4000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2", "a3")]
        ret = 0
        if pc == P60: evs.append(("p60", a[0], a[1], a[2])); ret = next(i60)
        elif pc == P64: evs.append(("p64", a[0], a[1], a[2])); ret = next(i64)
        elif pc == P76: evs.append(("p76", a[0], a[1], a[2]))
        elif pc == P88: evs.append(("p88", a[0], a[1], a[2]))
        elif pc == P92: evs.append(("p92", a[0], a[1]))
        elif pc == X10C7A: evs.append(("param", a[0], a[1]))
        elif pc == X10E82: evs.append(("request", a[0]))
        elif pc == X9124: evs.append(("timer", a[0], a[1], a[2], a[3]))
        else: evs.append(({X130D6: "misc", X10D60: "cleanup"}[pc],))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(70)
n = 0
paths = set()
for _ in range(200000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    put(mem, GP + 92, T92, 4)
    mem[BFD4] = random.randrange(256)
    idx = random.randrange(3)
    flag = random.choice([0, 0, 1])
    for i in range(3):
        put(mem, BFEC + 12 * i + 2, random.randrange(65536), 2)
        for k in range(4, 10):
            mem[BFEC + 12 * i + k] = random.randrange(256)
        mem[BFEC + 12 * i + 10] = random.choice([0, 5, 9, 10, 11])
        mem[BFEC + 12 * i], mem[BFEC + 12 * i + 1], mem[BFEC + 12 * i + 11] = (random.randrange(256) for _ in range(3))
    for i in range(43 * 3):
        mem[T92 + i] = random.choice([0, 0, random.randrange(256)])
    has_cur = random.random() < 0.6
    if has_cur:
        put(mem, BFDC, CUR, 4)
        for i in range(48):
            mem[CUR + i] = random.randrange(256)
        mem[CUR + 35] = random.choice([0, 1, 2, 5])
        mem[CUR + 36] = random.choice([0, 2, 4])
    else:
        put(mem, BFDC, 0, 4)
    p60seq = [random.choice([0, 0, 1]) for _ in range(3)]
    p64seq = [random.choice([0, 1, 1]) for _ in range(3)]
    snap = {a: mem.get(a, 0) for a in WATCH}
    w = dict(snap)
    exp = []
    handle = g(mem, BFEC + 12 * idx + 2, 2)
    f4 = BFEC + 12 * idx + 4
    hb = mem[BFD4]
    slot10 = BFEC + 12 * idx + 10

    if not has_cur:
        paths.add("nocur")
        cnt = w[slot10]
        for j in range(3):
            rec = T92 + 43 * j
            exp.append(("p60", rec + 3, f4, 6))
            if not p60seq[j]:
                continue
            while cnt <= 9:
                c = cnt; cnt = c + 1
                if snap[rec + c + 33]:
                    exp.append(("param", handle, snap[rec + c + 33]))
                    break
            w[slot10] = cnt
            break
    else:
        paths.add("cur")
        exp.append(("p88", hb, 16, 0x1f40))
        c35 = w[CUR + 35]
        if not flag and c35:
            w[CUR + c35 + 36] = 0
        c36 = w[CUR + 36]
        if c35 < c36:
            paths.add("stream")
            exp.append(("param", handle, snap[CUR + c35 + 37]))
            w[CUR + 35] = c35 + 1
        else:
            present = False
            for j in range(3):
                rec = T92 + 43 * j
                exp.append(("p60", CUR + 1, rec + 3, 6))
                if p60seq[j]:
                    present = True
                    break
            if not present:
                paths.add("create")
                sel = 0
                for j in range(3):
                    rec = T92 + 43 * j
                    exp.append(("p64", rec + 3, 0, 6))
                    if p64seq[j]:
                        sel = j
                        break
                rec = T92 + 43 * sel
                w[rec + 2] = snap[CUR + 0]
                w[rec + 1] = snap[CUR + 34]
                exp.append(("p76", rec + 3, CUR + 1, 6))
                exp.append(("p76", rec + 9, CUR + 7, 24))
                exp.append(("p76", rec + 33, CUR + 37, 10))
                exp.append(("misc",))
                exp.append(("p92", hb, 16))
                w[slot10] = 10
            else:
                paths.add("present")
            exp.append(("cleanup",))
            exp.append(("request", 1))
            exp.append(("timer", 0x960e, 0, 100, 0))
    evs = drive(idx * 0 + (0x11074 if not has_cur else 0x10eb2) * 0 + 0x10eb2,
                {"a0": idx, "a1": flag, "sp": SP, "gp": GP, "ra": DONE}, mem, p60seq, p64seq)
    assert evs == exp, (has_cur, flag, evs, exp)
    got = {a: mem.get(a, 0) for a in WATCH}
    assert got == w, (has_cur, [(hex(a), w[a], got[a]) for a in WATCH if got[a] != w[a]][:4])
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
