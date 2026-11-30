import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; PROV = 0x40000; SP = 0x30000000
BFDC, BFEC, BFE0 = 0x2000bfdc, 0x2000bfec, 0x2000bfe0
BFD4 = 0x2000bfd4
CUR = 0x20914000; T92 = 0x20911000; KEY = 0x20913000
P60, P76, WRAP = 0xe03c, 0xe04c, 0x11252
PADDR = {PROV + 60: P60, PROV + 76: P76}
# 0x11252 tail calls provider[80]; stop there to represent the wrapper
P80 = 0xe050
PADDR[PROV + 80] = P80
STOPS = set(PADDR.values())


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem, seq):
    evs = []
    it = iter(seq)
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=3000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2")]
        ret = 0
        if pc == P60: evs.append(("p60", a[0], a[1], a[2])); ret = next(it)
        elif pc == P76: evs.append(("copy", a[0], a[1], a[2]))
        else: evs.append(("wrap", a[0], a[1]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(72)
n = 0
paths = set()
for _ in range(200000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    put(mem, GP + 92, T92, 4)
    mem[BFD4] = random.randrange(256)
    for s in range(3):
        put(mem, BFEC + 12 * s + 2, random.choice([0xfffe, 0xfffe, random.randrange(65535)]), 2)
        for k in range(4, 10):
            mem[BFEC + 12 * s + k] = random.randrange(256)
    for i in range(129):
        mem[T92 + i] = random.randrange(256)
    for i in range(6):
        mem[KEY + i] = random.randrange(256)
    for i in range(16):
        mem[BFE0 + i] = random.randrange(256)
    # 0x10d9a reads slot handles at bfee/bffa/c006 (= bfec+2 +12...)
    has_cur = random.random() < 0.5
    if has_cur:
        put(mem, BFDC, CUR, 4)
        for i in range(8):
            mem[CUR + i] = random.randrange(256)
    else:
        put(mem, BFDC, 0, 4)
    tag = random.randrange(256)
    seq = [random.choice([0, 0, 1]) for _ in range(7)]
    snap = {BFE0 + i: mem[BFE0 + i] for i in range(16)}
    w = dict(snap)
    exp = []
    it = iter(seq)

    def reg():
        w[BFE0 + 1] = 1
        w[BFE0 + 2] = tag
        exp.append(("copy", BFE0 + 3, KEY, 6))
        w[BFE0 + 0] = 0
        exp.append(("wrap", mem[BFD4], 4))

    if has_cur:
        paths.add("cur")
        exp.append(("p60", CUR + 1, KEY, 6))
        if next(it):
            reg()
    else:
        free = next((i for i in range(3) if g(mem, BFEC + 12 * i + 2, 2) == 0xfffe), 3)
        if free > 2:
            paths.add("nofree")
        else:
            returned = False
            for s in range(3):
                if g(mem, BFEC + 12 * s + 2, 2) == 0xfffe:
                    continue
                exp.append(("p60", BFEC + 12 * s + 4, KEY, 6))
                if next(it):
                    paths.add("active_match")
                    returned = True
                    break
            if not returned:
                for j in range(3):
                    exp.append(("p60", T92 + 43 * j + 3, KEY, 6))
                    if next(it):
                        paths.add("tbl_match")
                        reg()
                        returned = True
                        break
                if not returned:
                    paths.add("none")
    evs = drive(0x11266, {"a0": tag, "a1": KEY, "sp": SP, "gp": GP, "ra": DONE}, mem, seq)
    assert evs == exp, (has_cur, evs, exp)
    got = {BFE0 + i: mem[BFE0 + i] for i in range(16)}
    assert got == w, (has_cur, [(hex(a), w[a], got[a]) for a in w if got[a] != w[a]])
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
