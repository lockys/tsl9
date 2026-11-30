import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; PROV = 0x40000; SP = 0x30000000
BFD4, BFD8, BFDA, BFEC = 0x2000bfd4, 0x2000bfd8, 0x2000bfda, 0x2000bfec
BUF = 0x20912000; T92 = 0x20911000
P60, P76, P104, P112, P244, P384, P80 = 0xe03c, 0xe04c, 0xe068, 0xe070, 0xe0f4, 0xe180, 0xe050
X13E98 = 0x13e98
PADDR = {PROV + 60: P60, PROV + 76: P76, PROV + 104: P104, PROV + 112: P112, PROV + 244: P244, PROV + 384: P384, PROV + 80: P80}
STOPS = set(PADDR.values()) | {X13E98}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem, A):
    evs = []
    i60 = iter(A["p60"]); i384 = iter(A["p384"])
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=6000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2", "a3")]
        ret = 0
        if pc == P112: evs.append(("alloc", a[0])); ret = A["alloc"]
        elif pc == P76: evs.append(("copy", a[0], a[1], a[2]))
        elif pc == P60: evs.append(("p60", a[0], a[1], a[2])); ret = next(i60)
        elif pc == P384: evs.append(("p384", a[0])); ret = next(i384)
        elif pc == P244: evs.append(("p244", a[0], g(mem, a[1], 2), a[2]))
        elif pc == P104: evs.append(("free", a[0]))
        elif pc == P80: evs.append(("p80", a[0], a[1]))
        else: evs.append(("send", a[0], a[1], a[2], a[3]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(71)
n = 0
paths = set()
for _ in range(200000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    put(mem, GP + 92, T92, 4)
    mem[BFD4] = random.randrange(256); mem[BFD8] = random.randrange(256)
    put(mem, BFDA, random.randrange(65536), 2)
    for s in range(3):
        put(mem, BFEC + 12 * s + 2, random.choice([0xfffe, random.randrange(65535)]), 2)
        mem[BFEC + 12 * s + 0] = random.randrange(256)
        mem[BFEC + 12 * s + 1] = random.randrange(256)
        for k in range(4, 10):
            mem[BFEC + 12 * s + k] = random.randrange(256)
        mem[BFEC + 12 * s + 10] = random.choice([0, 5, 9, 10, 11])
        mem[BFEC + 12 * s + 11] = random.randrange(256)
    for i in range(129):
        mem[T92 + i] = random.randrange(256)
    for i in range(136):
        mem[BUF + i] = 0
    entry = random.choice([0x110f8] * 4 + [0x11252])
    alloc_ok = random.random() < 0.85
    A = {"alloc": BUF if alloc_ok else 0, "p60": [random.choice([0, 0, 1]) for _ in range(9)],
         "p384": [random.choice([0, 1]) for _ in range(3)]}
    exp = []
    hb = mem[BFD4]
    if entry == 0x11252:
        paths.add("wrap")
        exp.append(("p80", hb, 4))
        evs = drive(entry, {"sp": SP, "gp": GP, "ra": DONE}, mem, A)
        assert evs == exp, (evs, exp)
        n += 1
        continue
    # model 0x110f8
    w = {BUF + i: 0 for i in range(136)}
    exp.append(("alloc", 136))
    if not alloc_ok:
        paths.add("noalloc")
    else:
        paths.add("build")
        w[BUF + 0] = 4; w[BUF + 1] = mem[BFD8]; w[BUF + 2] = 3
        exp.append(("copy", BUF + 3, T92, 133))
        i60 = iter(A["p60"]); i384 = iter(A["p384"])
        for k in range(3):
            rec = BUF + 43 * k
            w[rec + 3] = 0x80
            w[rec + 4] = 0
            for s in range(3):
                sb = BFEC + 12 * s
                h = g(mem, sb + 2, 2)
                if h == 0xfffe:
                    continue
                exp.append(("p60", rec + 6, sb + 4, 6))
                if not next(i60):
                    continue
                r384 = next(i384)
                exp.append(("p384", h))
                if r384 == 0:
                    w[rec + 3] = mem[sb + 0]
                if mem[sb + 10] > 9:
                    tmp = mem[T92 + 43 * k + 1]
                    exp.append(("p244", h, tmp, hb))
                    w[rec + 4] = mem[sb + 1]
                break
        dest = g(mem, BFDA, 2)
        exp.append(("send", dest, 240, BUF, 136))
        exp.append(("free", BUF))
    evs = drive(entry, {"sp": SP, "gp": GP, "ra": DONE}, mem, A)
    assert evs == exp, (alloc_ok, evs, exp)
    if alloc_ok:
        got = {BUF + i: mem.get(BUF + i, 0) for i in range(136)}
        assert got == w, [(hex(a), w[a], got[a]) for a in w if got[a] != w[a]][:5]
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
