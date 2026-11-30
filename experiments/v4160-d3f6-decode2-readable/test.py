import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; V = 0x2000bf5c; FILL = 0x4c000; W0 = 0x2000befc
CALL = {0x13c4e: "changed", FILL: "fill", 0xd052: "probe", 0xd05c: "rec", 0x10022: "r10022", 0xe220: "e220"}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def drive(pc, regs, mem, probe):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=1000)
        if pc == DONE:
            return evs, r
        nm = CALL[pc]
        a = [r[x] for x in ("a0", "a1", "a2")]
        ret = 0
        if nm == "probe":
            evs.append(nm)
            ret = probe
        elif nm in ("rec", "e220", "fill"):
            evs.append((nm, a[0], a[1], a[2]))
        elif nm == "r10022":
            evs.append((nm, a[0], a[1]))
        else:
            evs.append(nm)
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(48)
n = 0
kinds = set()
for _ in range(100000):
    mem = {0x40048: FILL & 255, 0x40049: (FILL >> 8) & 255, 0x4004a: 4}
    for k in range(12):
        mem[V + k] = random.choice([0, 1, 2, random.randrange(256)])
    mem[GP + 354] = random.choice([0, 1])
    mem[GP + 240] = random.choice([0, 1])
    mem[GP + 241] = random.choice([0, 1])
    mem[W0] = random.choice([0, 1, 2])
    msg = 0x20700000
    f = [random.randrange(256) for _ in range(12)]
    f[3] = (f[3] & ~3 & 255) | random.choice([0, 1, 2, 3])
    f[8] = random.choice([255, f[8]])
    for i, b in enumerate(f):
        mem[msg + i] = b
    # sometimes make stored values equal to the decoded ones (no-change paths)
    if random.random() < .4:
        k = f[3] & 3
        if k == 0:
            v = (f[5] + f[6]) >> 1
            mem[V + 6], mem[V + 7] = v & 255, v >> 8
        elif k == 1:
            v = ((((f[6] & 15) << 8) | f[5]) + (((f[4] & 63) << 6) | (f[3] >> 2))) >> 1
            mem[V + 4], mem[V + 5] = v & 255, v >> 8
        a5 = (f[9] & 127) if f[8] != 255 else ((f[5] >> 4) | ((f[6] & 7) << 4))
        a4 = ((f[4] & 3) << 8) | f[3]
        if random.random() < .5:
            mem[V + 8] = a5
            mem[V + 10], mem[V + 11] = a4 & 255, a4 >> 8
    kind = random.choice(["avg", "avg", "g60", "g62", "pair", "pair", "gb64", "g66", "clr", "req", "rep"])
    kinds.add(kind)
    entry = {"avg": 0xd3f6, "g60": 0xd468, "g62": 0xd472, "pair": 0xd47c, "gb64": 0xd4e0, "g66": 0xd4ea, "clr": 0xd4f4, "req": 0xd50a, "rep": 0xd53c}[kind]
    probe = random.choice([1, 1, 0, 2])
    m0 = dict(mem)
    w = [g(m0, V + k) for k in range(12)]
    evs, r = drive(entry, {"a0": msg, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem, probe)
    exp = []
    w60, w62, b64, w66 = w[4] | w[5] << 8, w[6] | w[7] << 8, w[8], w[10] | w[11] << 8
    if kind == "avg":
        k = f[3] & 3
        if k == 0:
            v = (f[5] + f[6]) >> 1
            if w62 != v:
                w[6], w[7] = v & 255, v >> 8
                exp = ["changed"]
        elif k == 1:
            v = ((((f[6] & 15) << 8) | f[5]) + (((f[4] & 63) << 6) | (f[3] >> 2))) >> 1
            if w60 != v:
                w[4], w[5] = v & 255, v >> 8
                exp = ["changed"]
    elif kind == "g60":
        assert r["a0"] == w60
    elif kind == "g62":
        assert r["a0"] == w62
    elif kind == "pair":
        a5 = (f[9] & 127) if f[8] != 255 else ((f[5] >> 4) | ((f[6] & 7) << 4))
        a4 = ((f[4] & 3) << 8) | f[3]
        if not (b64 == a5 and w66 == a4):
            w[8] = a5
            w[10], w[11] = a4 & 255, a4 >> 8
            exp = ["changed"]
    elif kind == "gb64":
        assert r["a0"] == b64
    elif kind == "g66":
        assert r["a0"] == w66
    elif kind == "clr":
        exp = [("fill", V, 0, 12)]
    elif kind == "req":
        exp.append("probe")
        if probe == 1:
            exp.append(("rec", 5, 10, 1) if not g(m0, GP + 354) else ("r10022", 1, 1))
    else:
        w0 = g(m0, W0)
        g240 = g(m0, GP + 240)
        if g240:
            if w0:
                exp.append(("e220", 76, 1, 0))
        else:
            if not w0:
                exp.append(("e220", 77, 1, 0))
    assert evs == exp, (kind, evs, exp)
    assert [g(mem, V + k) for k in range(12)] == w, kind
    if kind == "rep":
        g240, w0 = g(m0, GP + 240), g(m0, W0)
        want = g(m0, GP + 241)
        if g240 and w0:
            want = 1
        if (not g240) and (not w0):
            want = 0
        assert g(mem, GP + 241) == want
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
