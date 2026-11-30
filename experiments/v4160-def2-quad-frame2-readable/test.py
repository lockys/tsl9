import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; R = 0x2000bf68; BF5F = 0x2000bf5f; FILL = 0x4c000
CALL = {0x81b0: "now", 0xdeec: "r25", 0xd3c6: "pend", 0xeca8: "upd", 0x13c4e: "changed", 0xd052: "probe", 0xfe1c: "out",
        0x167a6: "event", 0xb254: "tcb", 0xdea0: "req", 0xd810: "disp", FILL: "fill"}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem, A):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=4000)
        if pc == DONE:
            return evs, r
        nm = CALL[pc]
        a = [r[x] for x in ("a0", "a1", "a2", "a3", "a4", "a5")]
        ret = 0
        if nm == "now":
            evs.append(nm)
            ret = A["now"]
        elif nm == "probe":
            evs.append(nm)
            ret = A["probe"]
        elif nm == "upd":
            evs.append((nm, *a))
        elif nm == "fill":
            evs.append((nm, a[0], a[1], a[2]))
        elif nm in ("changed", "r25"):
            evs.append(nm)
        else:
            evs.append((nm, a[0]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(55)
n = 0
kinds = set()
fired = 0
for _ in range(120000):
    cfgp = 0x20500000
    mem = {GP + 84: cfgp & 255, GP + 85: (cfgp >> 8) & 255, GP + 86: (cfgp >> 16) & 255, GP + 87: cfgp >> 24,
           0x40048: FILL & 255, 0x40049: (FILL >> 8) & 255, 0x4004a: 4}
    for i in range(8):
        mem[cfgp + i] = random.randrange(256)
    mem[cfgp + 6] = random.choice([0, 0x10, 0x90, random.randrange(256)])
    mem[cfgp + 5] = random.choice([0, 0x24, 0x48, 0xff, random.randrange(256)])
    for k in range(28):
        mem[R + k] = random.choice([2, 2, 2, 1, 0, 3])
    for k in (12, 13):
        mem[R + k] = random.choice([0, 1, 2, 3])
    put(mem, R + 16, random.choice([0, 1000, 50000]), 4)
    put(mem, R + 20, random.choice([0, 1000, 50000]), 4)
    mem[GP + 257] = random.choice([0, 1])
    mem[GP + 357] = random.choice([7, 8, 0, 3])
    mem[BF5F] = random.choice([0, 1])
    msg = 0x20700000
    f = [random.randrange(256) for _ in range(12)]
    f[3] = random.choice([0x11, 0x21, 0x12, 0x22, 0x10, 0x01, f[3]])
    for i, b in enumerate(f):
        mem[msg + i] = b
    kind = random.choice(["frame"] * 6 + ["g69", "r24", "c26", "mask", "clr"])
    kinds.add(kind)
    entry = {"frame": 0xdef2, "g69": 0xe038, "r24": 0xe042, "c26": 0xe048, "mask": 0xe058, "clr": 0xe0a4}[kind]
    A = {"now": random.choice([0, 500, 1000, 4000, 9000, 60000]), "probe": random.choice([2, 0])}
    m0 = dict(mem)
    w = {k: g(m0, R + k) for k in range(28)}
    act = g(m0, GP + 257)
    c6, c5, kv = g(m0, cfgp + 6), g(m0, cfgp + 5), g(m0, GP + 357)
    evs, r = drive(entry, {"a0": msg, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem, A)
    exp = []

    def u32(off):
        return sum(w[off + j] << (8 * j) for j in range(4))

    def setu32(off, v):
        for j in range(4):
            w[off + j] = (v >> (8 * j)) & 255

    def debounce(x, y, st, t):
        if not x:
            return 0
        s = w[st]
        if s == 0:
            if y:
                exp.append("now")
                setu32(t, A["now"])
                w[st] = 1
            return 0
        if s == 1:
            if not y:
                w[st] = 0
                return 0
            exp.append("now")
            if ((A["now"] - u32(t)) & 0xffffffff) < ((x * 1000) & 0xffffffff):
                return 0
            w[st] = 2
            return y
        if s == 2:
            if not y:
                w[st] = 0
        return 0

    def quad(pa, pb, v):
        global act
        w[pa] = v
        if ((v - 1) & 255) > 1:
            return
        if w[pb] != v:
            w[pb] = v
            exp.append("changed")
        q = [w[2], w[3], w[4], w[5]]
        if all(x == 2 for x in q):
            if act:
                act = 0
                if c6 & 16:
                    if c6 & 128:
                        exp.append("probe")
                        if A["probe"] != 2:
                            exp.append(("out", 0))
                    else:
                        exp.append(("out", 0))
                exp.append(("event", 105))
        elif 1 in q:
            if not act:
                act = 1
                if c6 & 16:
                    exp.append(("out", 1))
                exp.extend([("event", 104), ("tcb", 0)])

    if kind == "frame":
        k78 = ((kv - 7) & 255) <= 1
        ww = f[4] | (f[5] << 8)
        lo, hi = f[3] & 15, f[3] & 240
        y = ((ww >> 4) & 1 if k78 else int((ww & 260) != 0)) if lo == 1 else 0
        if debounce((c5 >> 2) & 7, y, 12, 16):
            exp.append("r25")
            fired += 1
        y = ((ww >> 5) & 1 if k78 else (ww >> 3) & 1) if hi == 16 else 0
        if debounce(c5 >> 5, y, 13, 20):
            exp.append(("pend", (int(g(m0, BF5F) != 0) ^ 1) & 255))
            fired += 1
        quad(7, 2, f[3] & 15)
        quad(9, 4, f[3] >> 4)
        exp.append(("upd", GP + 258, f[3] & 15, 114, 115, 1, 2))
        exp.append(("upd", GP + 259, f[3] >> 4, 122, 123, 1, 2))
    elif kind == "g69":
        assert r["a0"] == w[1]
    elif kind == "r24":
        exp = [("req", 24)]
    elif kind == "c26":
        w[24] = 26
        exp = [("disp", 0)]
    elif kind == "mask":
        assert r["a0"] == int(w[2] == 1) | (2 if w[4] == 1 else 0) | (4 if w[3] == 1 else 0) | (8 if w[5] == 1 else 0)
    else:
        exp = [("fill", R, 0, 28)]
    assert evs == exp, (kind, evs, exp)
    assert {k: g(mem, R + k) for k in range(28)} == w and g(mem, GP + 257) == act, kind
    n += 1
res = {"cases": n, "kinds": sorted(kinds), "debounce_fired": fired}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
