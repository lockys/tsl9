import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; RB = 0x2000befc; CA, CB = 0x2000c1d8, 0x2000c272
CALL = {0xbd6e: "z0", 0x10402: "metric", 0xef6c: "ef6c", 0xb6a8: "b6a8", 0xf016: "f016", 0xc7e8: "c7e8",
        0xcd44: "cd44", 0x9124: "timer", 0xa204: "a204", 0x12a08: "send"}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def rb(m, a, n):
    return [m.get(a + j, 0) for j in range(n)]


def drive(pc, regs, mem, A):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=6000)
        if pc == DONE:
            return evs, r
        nm = CALL[pc]
        a = [r[x] for x in ("a0", "a1", "a2", "a3")]
        ret = 0
        if nm == "z0":
            evs.append((nm, a[0]))
        elif nm in ("metric", "ef6c", "b6a8", "cd44"):
            evs.append(nm)
            ret = A[nm]
        elif nm == "f016":
            evs.append((nm, a[0], a[1]))
        elif nm == "c7e8":
            evs.append(nm)
            ret = A["c7e8"]
            mem[a[0]] = A["c7out"]
        elif nm == "timer":
            evs.append((nm, a[0], a[1], a[2], a[3]))
        elif nm == "a204":
            evs.append((nm, a[0]))
        else:
            evs.append((nm, tuple(rb(mem, a[0], 12))))
        regs = dict(r, a0=ret)
        pc = r["ra"]


def SETM(b, mask, val):
    return ((b & ~mask) | val) & 255


def sg(x):
    return x - (1 << 32) if x & 0x80000000 else x


def model(m, R, cfg, kind, alt, ca, cb, A, exp):
    st = {"ch": 0}
    s1 = m[3] & 3
    k78 = ((kind - 7) & 255) <= 1

    def fin():
        if st["ch"]:
            exp.append(("send", tuple(m)))

    def bea4():
        if R[16] == 15 and k78:
            R[16] = 0
            st["ch"] = 1
            R[1] ^= 1
            m[6] = SETM(m[6], 192, 128)

    def mtr():
        exp.append("metric")
        return A["metric"]

    def bf24():
        exp.append("ef6c")
        m[3] = SETM(m[3], 4, (A["ef6c"] & 1) << 2)
        st["ch"] = 1

    if s1 not in (0, 1):
        fin()
        return
    if s1 == 0:
        s2 = cfg[10]
        if s2 & 2:
            v = m[9]
            if (v & 15) == 9:
                m[9] = SETM(v, 3, 2)
                st["ch"] = 1
        if s2 & 8:
            b10 = m[10]
            if (b10 & 3) == 2:
                v = m[9]
                if (v & 48) == 16:
                    m[9] = SETM(v, 48, 32)
                    st["ch"] = 1
            if (m[9] & 192) == 128 and (b10 & 192) == 64:
                m[10] = SETM(m[10], 192, 128)
                st["ch"] = 1
        if not R[19]:
            if R[21] or R[20] or R[22]:
                bf24()
            elif not (m[3] & 4):
                if R[23]:
                    m[3] |= 4
                    st["ch"] = 1
            else:
                exp.append("b6a8")
                if A["b6a8"]:
                    if R[23]:
                        m[3] |= 4
                        st["ch"] = 1
                else:
                    R[19] = 1
                    if s2 & 48:
                        t = mtr()
                        if not (((cfg[10] >> 4) & 3) * 10 < sg(t)):
                            exp.append(("f016", (cfg[10] >> 6) + 1, 1))
                            m[3] = SETM(m[3], 4, 0)
                            st["ch"] = 1
            bea4()
            fin()
            return
        if not (m[3] & 4):
            R[19] = 0
            if R[22]:
                exp.append(("z0", 0))
        elif R[19] > 5:
            if R[22]:
                bf24()
        else:
            R[19] = (R[19] + 1) & 255
            if R[19] <= 5:
                if s2 & 48:
                    t = mtr()
                    if not (((cfg[10] >> 4) & 3) * 10 < sg(t)):
                        m[3] = SETM(m[3], 4, 0)
                        st["ch"] = 1
            elif cfg[3] & 32:
                exp.append(("z0", 1))
        bea4()
        fin()
        return
    # ---- k == 1
    if R[17]:
        st["ch"] = 1
        R[17] = (R[17] - 1) & 255
        m[3] = SETM(m[3], 96, 64)
    if R[18]:
        R[18] = (R[18] - 1) & 255
        m[3] = SETM(m[3], 96, 64)
        m[4] = SETM(m[4], 48, 32)
        st["ch"] = 1
    if alt:
        exp.append("c7e8")
        st["ch"] = A["c7out"]
        r = A["c7e8"]
        if r:
            if not k78:
                s = 2 if r == 1 else 1
                m[8] = ((s << 6) | (m[8] & 63)) & 255
            else:
                m[9] = SETM(m[9], 16, int(r == 1) << 4)
            exp.append("cd44")
            if A["cd44"]:
                exp.append(("timer", 0xb5f6, 0, 50, 0))
        if R[24]:
            R[24] = 0
            if (cfg[7] & 48) == 32 and ((kind - 1) & 255) > 1 and (ca & 2) and (cb & 48) == 48:
                if not k78:
                    m[8] = SETM(m[8], 192, 128)
                else:
                    m[9] |= 16
                st["ch"] = 1
    a4 = 0
    target = "c2b8"
    if R[16]:
        idx = (R[16] - 1) & 255
        a4 = kind
        target = "c194"
        if idx <= 17:
            t1 = {0: (5, 63, 1), 1: (3, 24, 16), 3: (4, 192, 128), 4: (3, 96, 64), 8: (6, 63, 1), 9: (4, 12, 8),
                  11: (4, 3, 2), 12: (4, 48, 32), 16: (6, 63, 5), 17: (6, 63, 59)}
            if idx in t1:
                b, mk, vv = t1[idx]
                m[b] = SETM(m[b], mk, vv)
            elif idx == 2:
                m[5] |= 63
            elif idx == 10:
                m[6] |= 63
            elif idx == 14:
                if k78:
                    a4 = 0
                    target = "c19c"
                else:
                    R[1] ^= 1
                    m[9] = SETM(m[9], 12, 8)
                    target = "c27a"
        if target == "c194":
            if not k78:
                target = "c27a"
            else:
                a4 = 1
                target = "c19c"
        if target == "c19c":
            idx = (R[16] - 6) & 255
            if idx <= 10:
                t2 = {0: 1, 1: 4, 2: 16, 8: 64}
                if idx in t2:
                    m[9] |= t2[idx]
                elif idx == 10:
                    m[8] |= 64
                    m[10] |= 96
            target = "c308" if a4 else "c2b8"
        elif target == "c27a":
            target = "c308"
            if ((a4 - 5) & 250) == 0:
                idx = (R[16] - 6) & 255
                if idx <= 10:
                    t3 = {0: (6, 192, 128), 1: (8, 48, 32), 2: (8, 192, 128), 8: (9, 3, 2), 10: (5, 192, 128)}
                    if idx in t3:
                        b, mk, vv = t3[idx]
                        m[b] = SETM(m[b], mk, vv)
        if target == "c308":
            R[16] = 0
            st["ch"] = 1
            target = "c2b8"
    exp.append(("a204", 0))
    fin()


IMG = (pathlib.Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
ROM = {0x19e00 + i: IMG[0x19e00 - 0x8000 + i] for i in range(0x100)}
random.seed(37)
n = 0
cases = {}
for _ in range(200000):
    cfgp = 0x20500000
    mem = dict(ROM)
    mem.update({GP + 84: cfgp & 255, GP + 85: (cfgp >> 8) & 255, GP + 86: (cfgp >> 16) & 255, GP + 87: cfgp >> 24})
    for i in range(16):
        mem[cfgp + i] = random.randrange(256)
    mem[GP + 357] = random.randrange(0, 12)
    mem[GP + 354] = random.choice([0, 1, 1])
    mem[CA] = random.randrange(256)
    mem[CB] = random.choice([0x30, 0x30, random.randrange(256)])
    for k in range(25):
        mem[RB + k] = random.choice([0, 0, 1, 2, 5, 6, 15, 17, random.randrange(256)])
    mem[RB + 16] = random.choice([0, 15, random.randrange(0, 30)])
    mem[RB + 19] = random.choice([0, 1, 5, 6, 9])
    msg = 0x20700000
    f = [random.randrange(256) for _ in range(12)]
    f[3] = (f[3] & ~3 & 255) | random.choice([0, 0, 1, 1, 2, 3])
    if random.random() < .3:
        f[3] |= 4
    for i, b in enumerate(f):
        mem[msg + i] = b
    A = {"metric": random.choice([0, 5, 30, 100]), "ef6c": random.getrandbits(8), "b6a8": random.choice([0, 1]),
         "c7e8": random.choice([0, 1, 2]), "c7out": random.choice([0, 0, 1]), "cd44": random.choice([0, 1])}
    m0 = dict(mem)
    m = list(f)
    R = [g(m0, RB + k) for k in range(25)]
    cfg = [g(m0, cfgp + i) for i in range(16)]
    kind, alt, ca, cb = g(m0, GP + 357), g(m0, GP + 354), g(m0, CA), g(m0, CB)
    evs, r = drive(0xbd88, {"a0": msg, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem, A)
    exp = []
    model(m, R, cfg, kind, alt, ca, cb, A, exp)
    key = (f[3] & 3, kind in (7, 8))
    assert evs == exp, (key, R[16], R[19], [(a, b) for a, b in zip(evs, exp) if a != b][:2], len(evs), len(exp))
    assert [g(mem, RB + k) for k in range(25)] == R and rb(mem, msg, 12) == m, key
    cases[str(key)] = cases.get(str(key), 0) + 1
    n += 1
res = {"cases": n, "by_k_kind78": cases}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
