import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; W = 0x2000befc; BF18 = 0x2000bf18; BF1C = 0x2000bf1c; FILL = 0x4c000
CALL = {0xef76: "ef76", 0xbd6e: "z0", 0x9454: "pset", FILL: "fill", 0xebac: "ebac", 0xe220: "e220", 0x13c4e: "changed"}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=1000)
        if pc == DONE:
            return evs, r
        nm = CALL[pc]
        a = [r[x] for x in ("a0", "a1", "a2")]
        if nm in ("ef76", "z0", "pset"):
            evs.append((nm, a[0]))
        elif nm in ("fill", "ebac", "e220"):
            evs.append((nm, a[0], a[1], a[2]))
        else:
            evs.append(nm)
        regs = dict(r, a0=0)
        pc = r["ra"]


random.seed(38)
n = 0
kinds = set()
for _ in range(60000):
    mem = {0x40048: FILL & 255, 0x40049: (FILL >> 8) & 255, 0x4004a: 4}
    for k in range(32):
        mem[W + k] = random.choice([0, 0, 1, 2, random.randrange(256)])
    mem[BF18] = random.choice([0, 1, 2, 3])
    msg = 0x20700000
    f = [random.randrange(256) for _ in range(12)]
    for i, b in enumerate(f):
        mem[msg + i] = b
    kind = random.choice(["g12", "reset", "s50", "clr", "cls", "cls", "cls", "lk"])
    kinds.add(kind)
    entry = {"g12": 0xc35a, "reset": 0xc364, "s50": 0xc3ac, "clr": 0xc3be, "cls": 0xc3d4, "lk": 0xc462}[kind]
    m0 = dict(mem)
    w = [g(m0, W + k) for k in range(32)]
    lk = g(m0, BF18)
    exp = []
    evs, r = drive(entry, {"a0": msg, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem)
    if kind == "g12":
        assert r["a0"] == w[22]
    elif kind == "reset":
        if w[20]:
            exp.append(("ef76", 0))
        if w[22]:
            exp.append(("z0", 0))
        if w[23]:
            w[23] = 0
    elif kind == "s50":
        w[18] = 50
        exp = [("pset", 1)]
    elif kind == "clr":
        exp = [("fill", W, 0, 28)]
    elif kind == "cls":
        if f[4] & 64:
            code = 71
        elif f[4] & 128:
            code = 72
        elif f[5] & 1:
            code = 73
        else:
            code = 74 if f[5] & 2 else 70
        exp.append(("ebac", code, 70, BF1C))
        k = f[3] & 3
        if lk != k:
            lk = k
            w[28] = k
            exp.append(("e220", 78 if k == 1 else 79, 1, 0))
            exp.append("changed")
    else:
        assert r["a0"] == int(lk == 1)
    assert evs == exp, (kind, evs, exp)
    assert [g(mem, W + k) for k in range(32)] == w and g(mem, BF18) == lk, kind
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
