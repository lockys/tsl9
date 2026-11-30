import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; REC = 0x2000bf38; M44 = 0x2000bf44
IMG = (pathlib.Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
T = 0x1a078
ROM = {T + i: IMG[T - 0x8000 + i] for i in range(0x200)}
CALL = {0x12a08: "send", 0x13c4e: "changed", 0xe220: "e220", 0xa00c: "hold", 0xcc54: "p0", 0xbce0: "bce0", 0xf9ec: "f9ec"}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def rb(m, a, n):
    return [m.get(a + j, 0) for j in range(n)]


def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=2000)
        if pc == DONE:
            return evs, r
        nm = CALL[pc]
        a = [r[x] for x in ("a0", "a1", "a2")]
        if nm == "send":
            evs.append((nm, tuple(rb(mem, a[0], 12))))
            return evs, r
        if nm == "e220":
            evs.append((nm, a[0], a[1], a[2]))
        elif nm == "hold":
            evs.append((nm, a[0]))
        else:
            evs.append(nm)
        regs = dict(r, a0=0)
        pc = r["ra"]


def SETM(b, mask, val):
    return ((b & ~mask) | val) & 255


random.seed(46)
n = 0
kinds = set()
for _ in range(120000):
    mem = dict(ROM)
    mem[REC] = random.choice([0, 1, 1, 1])
    mem[REC + 1] = random.choice([0, 1, 2, 5, 5, 7, 9])
    mem[REC + 2] = random.choice([0, 1, 2, 255, 255, 4])
    mem[REC + 3] = random.choice([0, 1, 2, 5])
    mem[M44] = random.choice([0, 1, 2, 4, 5])
    mem[M44 + 1] = random.choice([0, 1, 7])
    mem[GP + 228] = random.choice([0, 1, 2, 4, 5, 6])
    msg = 0x20700000
    f = [random.randrange(256) for _ in range(12)]
    f[7] = random.choice([0, 1, 7, f[7]])
    if random.random() < .3:
        f[5] = (f[5] & 0x1f) | (mem[M44] << 5)
    for i, b in enumerate(f):
        mem[msg + i] = b
    kind = random.choice(["rec", "rec", "state"])
    kinds.add(kind)
    m0 = dict(mem)
    exp = []
    m = list(f)
    if kind == "rec":
        evs, r = drive(0xcedc, {"a0": msg, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem)
        active, idx, step, count = [g(m0, REC + k) for k in range(4)]
        if active:
            a4 = step
            a5 = m[4]
            goto_hi = False
            if a4 != 255:
                step = (a4 + 1) % 3
                if a4 != 0:
                    a4 = 0
                    goto_hi = True
            if not goto_hi:
                a4 = idx
                count = (count - 1) & 255
                if not count:
                    active = 0
            if not goto_hi and a4 == 5:
                m[5] = SETM(m[5], 3, 1)
                m[4] = a5 & 0x8f
            else:
                m[4] = ((a5 & 0x8f) | ((a4 & 7) << 4)) & 255
            nib = (m[4] + 1) & 15
            m[4] = SETM(m[4], 15, nib)
            m[3] = IMG[T - 0x8000 + (a4 << 4) + nib]
            exp.append(("send", tuple(m)))
        assert [g(mem, REC + k) for k in range(4)] == [active, idx, step, count]
        assert evs == exp, (evs, exp)
        if active or True:
            pass
    else:
        evs, r = drive(0xcf96, {"a0": msg, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem)
        m44, m45, g228 = g(m0, M44), g(m0, M44 + 1), g(m0, GP + 228)
        a0 = f[5] >> 5
        if m44 != a0:
            m44 = a0
            if ((g228 - 1) & 255) > 3:
                if a0 == 1:
                    exp += ["p0", "bce0"]
            elif ((a0 - 1) & 255) <= 3:
                exp.append(("e220", a0 + 62, 1, 0))
            g228 = m44
            exp.append("changed")
        exp.append(("hold", f[7]))
        if m45 != f[7]:
            m45 = f[7]
            if m44 == 4:
                exp.append("f9ec")
            exp.append("changed")
        assert evs == exp, (evs, exp)
        assert (g(mem, M44), g(mem, M44 + 1), g(mem, GP + 228)) == (m44, m45, g228)
    assert rb(mem, msg, 12) == m
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
