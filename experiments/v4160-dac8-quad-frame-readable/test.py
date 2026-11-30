"""0xDAC8 with the real 0xD956 underneath: also checks quad.c when `pb` aliases the slot array (BF6B, BF6D)."""
import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; R = 0x2000bf68
CALL = {0x13c4e: "changed", 0xd052: "probe", 0xfe1c: "out", 0x167a6: "event", 0xb254: "tcb", 0xeca8: "upd", 0x18232: "r18232"}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def drive(pc, regs, mem, A):
    evs = []
    ur = list(A["upd"])
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=3000)
        if pc == DONE:
            return evs, r
        nm = CALL[pc]
        a = [r[x] for x in ("a0", "a1", "a2", "a3", "a4", "a5")]
        ret = 0
        if nm == "probe":
            evs.append(nm)
            ret = A["probe"]
        elif nm == "upd":
            evs.append((nm, *a))
            ret = ur.pop(0)
        elif nm == "changed":
            evs.append(nm)
        else:
            evs.append((nm, a[0]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(53)
n = 0
began = ended = 0
for _ in range(100000):
    cfgp = 0x20500000
    mem = {GP + 84: cfgp & 255, GP + 85: (cfgp >> 8) & 255, GP + 86: (cfgp >> 16) & 255, GP + 87: cfgp >> 24}
    for i in range(8):
        mem[cfgp + i] = random.randrange(256)
    mem[cfgp + 6] = random.choice([0, 0x10, 0x80, 0x90, random.randrange(256)])
    mem[cfgp + 1] = random.choice([0x10, 0x00, 0x18, random.randrange(256)])
    for k in range(12):
        mem[R + k] = random.choice([2, 2, 2, 1, 0, 3])
    mem[GP + 257] = random.choice([0, 1])
    mem[GP + 260] = random.choice([0, 1, 2])
    mem[GP + 261] = random.choice([0, 1, 2])
    msg = 0x20700000
    f = [random.randrange(256) for _ in range(12)]
    f[3] = random.choice([0x22, 0x21, 0x12, 0x11, 0x20, 0x02, f[3]])
    for i, b in enumerate(f):
        mem[msg + i] = b
    A = {"probe": random.choice([2, 0]), "upd": [random.choice([0, 1]), 0]}
    m0 = dict(mem)
    w = {k: g(m0, R + k) for k in range(12)}       # w[2..5] = BF6A..BF6D, w[8] = BF70, w[10] = BF72, w[11] = BF73, w[1] = BF69
    act = g(m0, GP + 257)
    c6, c1 = g(m0, cfgp + 6), g(m0, cfgp + 1)
    evs, r = drive(0xdac8, {"a0": msg, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem, A)
    exp = []

    def quad(pa, pb, v):
        global act, began, ended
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
                ended += 1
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
                began += 1
                if c6 & 16:
                    exp.append(("out", 1))
                exp.extend([("event", 104), ("tcb", 0)])

    quad(8, 3, f[3] & 15)
    quad(10, 5, f[3] >> 4)
    exp.append(("upd", GP + 260, f[3] & 15, 116, 117, 1, 2))
    if A["upd"][0] and (c1 & 24) == 16:
        s260 = g(m0, GP + 260)
        if s260 == 1:
            exp.append(("r18232", 5))
        elif s260 == 2:
            exp.append(("r18232", 6))
    exp.append(("upd", GP + 261, f[3] >> 4, 124, 125, 1, 2))
    v = f[10] & 15
    w[11] = v
    if 1 <= v <= 4:
        b = int(v != 2)
        if w[1] != b:
            w[1] = b
            exp += ["changed", ("event", int(b == 0) + 198)]
    assert evs == exp, (evs, exp)
    assert {k: g(mem, R + k) for k in range(12)} == w and g(mem, GP + 257) == act
    n += 1
res = {"cases": n, "began": began, "ended": ended}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
