import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SEL = 0x2000c22e
CALL = {0xeca8: "upd", 0x18232: "r18232", 0xebac: "ebac", 0x12a08: "send"}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def rb(m, a, n):
    return [m.get(a + j, 0) for j in range(n)]


def drive(pc, regs, mem, upd_ret):
    evs = []
    rets = list(upd_ret)
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=2000)
        if pc == DONE:
            return evs, r
        nm = CALL[pc]
        a = [r[x] for x in ("a0", "a1", "a2", "a3", "a4", "a5")]
        ret = 0
        if nm == "upd":
            evs.append((nm, a[0], a[1], a[2], a[3], a[4], a[5]))
            ret = rets.pop(0) if rets else 0
        elif nm == "r18232":
            evs.append((nm, a[0]))
        elif nm == "ebac":
            evs.append((nm, a[0], a[1], a[2]))
        else:
            evs.append((nm, tuple(rb(mem, a[0], 12))))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(39)
n = 0
kinds = set()
codes = set()
for _ in range(120000):
    cfgp = 0x20500000
    mem = {GP + 84: cfgp & 255, GP + 85: (cfgp >> 8) & 255, GP + 86: (cfgp >> 16) & 255, GP + 87: cfgp >> 24}
    for i in range(16):
        mem[cfgp + i] = random.randrange(256)
    mem[cfgp + 1] = random.choice([8, 0, 24, 16, 0x28, random.randrange(256)])
    mem[cfgp + 10] = random.choice([0, 4, 8, 12, random.randrange(256)])
    for k in (216, 217, 218):
        mem[GP + k] = random.choice([0, 1, 2, 3])
    mem[SEL] = random.choice([8, 12, 0, random.randrange(256)])
    msg = 0x20700000
    f = [random.randrange(256) for _ in range(12)]
    f[3] = (f[3] & ~3 & 255) | random.choice([0, 1, 1, 2])
    for fld in random.sample([4, 5, 6, 7, 8], random.randrange(0, 5)):
        f[fld] = random.choice([0, f[fld] & 0x0f, f[fld] & 0xf0, 0x80, 0x40, 0x20, 0x09, 0x49])
    if random.random() < .3:
        f[3] &= 0x03
    for i, b in enumerate(f):
        mem[msg + i] = b
    kind = random.choice(["c", "c", "c", "rw"])
    kinds.add(kind)
    ur = [random.choice([0, 1])]
    m0 = dict(mem)
    cfg = [g(m0, cfgp + i) for i in range(16)]
    gp = {k: g(m0, GP + k) for k in (216, 217, 218)}
    exp = []
    evs, r = drive(0xc472 if kind == "c" else 0xc60e, {"a0": msg, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem, ur)
    m = list(f)
    k = f[3] & 3
    if kind == "c":
        if k == 0:
            exp.append(("upd", GP + 216, f[8] & 3, 120, 121, 2, 1))
            if ur[0] and (cfg[1] & 24) == 8:
                if gp[216] == 1:
                    exp.append(("r18232", 5))
                elif gp[216] == 2:
                    exp.append(("r18232", 6))
            exp.append(("upd", GP + 217, (f[8] >> 2) & 3, 128, 129, 2, 1))
            exp.append(("upd", GP + 218, f[8] >> 6, 136, 137, 2, 1))
        elif k == 1:
            a, b = f[7], f[6]
            code = None
            for cond, v in ((a & 12, 19), (a & 48, 20), (b & 12, 21), (b & 48, 22), (a & 192, 23), (f[8] & 3, 24), (b & 192, 25), (a & 3, 26)):
                if cond:
                    code = v
                    break
            if code is None:
                c3, c4, c5 = f[3], f[4], f[5]
                for cond, v in (((c3 & 12) == 8, 43), ((c3 & 48) == 32, 44), ((c3 & 192) == 128, 45), ((c4 & 3) == 2, 46),
                                ((c4 & 12) == 8, 47), ((c4 & 48) == 32, 48), ((c4 & 192) == 128, 49), ((c5 & 3) == 2, 50),
                                ((b & 3) == 2, 31), ((c5 & 192) == 128, 32), ((c5 & 48) == 32, 33), ((c5 & 12) == 8, 34)):
                    if cond:
                        code = v
                        break
            if code is None:
                code = 0
            codes.add(code)
            exp.append(("ebac", code, 0, GP + 208))
    else:
        if k == 0:
            cfg10 = cfg[10]
            ch = 0
            done = False
            if (cfg10 & 4) and (m[8] & 15) == 9:
                m[8] = (m[8] & ~3 & 255) | 2
                ch = 1
            if (cfg10 & 8) and (g(m0, SEL) & 12) == 8 and (m[8] & 192) == 64:
                m[8] = (m[8] & 63) | 128
                exp.append(("send", tuple(m)))
                done = True
            if not done and ch:
                exp.append(("send", tuple(m)))
    assert evs == exp, (kind, k, evs, exp)
    assert rb(mem, msg, 12) == m
    n += 1
res = {"cases": n, "kinds": sorted(kinds), "codes": sorted(codes)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
