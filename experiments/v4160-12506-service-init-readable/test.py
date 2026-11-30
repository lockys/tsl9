import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; PROV = 0x40000; SP = 0x30000000
BFD4, BFEC, BFC8, BFDA = 0x2000bfd4, 0x2000bfec, 0x2000bfc8, 0x2000bfda
PF = {72: 0xe048, 128: 0xe080, 340: 0xe154, 360: 0xe168, 196: 0xe0c4, 200: 0xe0c8, 80: 0xe050}
PADDR = {PROV + k: v for k, v in PF.items()}
STOPS = set(PADDR.values())


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def sr(x):
    return ("sp", x - SP) if SP - 0x40 <= x <= SP + 0x40 else x


def drive(pc, regs, mem, ids):
    evs = []
    it = iter(ids)
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=3000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2")]
        rev = {v: off for off, v in PF.items()}
        off = rev[pc]
        ret = 0
        if off == 72: evs.append(("fill", sr(a[0]), a[1], a[2]))
        elif off == 128: evs.append(("register", a[0])); ret = next(it)
        elif off == 340: evs.append(("cfg", a[0], a[1]))
        elif off == 360: evs.append(("attr", a[0], a[1], tuple(mem.get(a[2] + i, 0) for i in range(a[1]))))
        elif off == 196: evs.append(("p196",))
        elif off == 200: evs.append(("p200", a[0]))
        elif off == 80: evs.append(("p80", a[0], a[1]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(88)
n = 0
for _ in range(50000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    for a in (BFD4, BFEC, BFC8):
        for i in range(36):
            mem[a + i] = random.randrange(256)
    id1 = random.randrange(256); id2 = random.randrange(256)
    exp = []
    exp.append(("fill", BFD4, 0, 24))
    exp.append(("fill", BFEC, 0, 36))
    exp.append(("register", 0x119c8))
    exp += [("cfg", 2, 80), ("cfg", 7, 6), ("cfg", 8, 160), ("cfg", 13, 100)]
    exp.append(("attr", 1039, 4, (0, 0, 0, 0)))
    exp.append(("attr", 1032, 1, (2,)))
    exp.append(("attr", 1033, 1, (1,)))
    exp.append(("attr", 1034, 1, (3,)))
    exp.append(("attr", 1037, 1, (1,)))
    exp.append(("p196",))
    exp.append(("p200", id1))
    exp.append(("p80", id1, 1))
    exp.append(("fill", BFC8, 0, 12))
    exp.append(("register", 0x11442))
    evs = drive(0x12506, {"sp": SP, "gp": GP, "ra": DONE}, mem, [id1, id2])
    assert evs == exp, (evs, exp)
    # verify explicit writes: 0x2000bfda=0xfffe, handler ids, slot init
    assert g(mem, BFDA, 2) == 0xfffe
    assert mem[BFD4] == id1 and mem[BFC8] == id2
    for i in range(3):
        assert mem[BFEC + 12 * i] == 0x80 and g(mem, BFEC + 12 * i + 2, 2) == 0xfffe
    n += 1
res = {"cases": n}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
