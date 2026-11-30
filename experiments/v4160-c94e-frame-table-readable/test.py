import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; P = 0x2000bf24; CA, CB = 0x2000c1d8, 0x2000c272
CALL = {0xa02e: "a02e", 0xc7e8: "c7e8", 0x12a08: "send"}
IMG = (pathlib.Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
ROMBASE, ROMLEN = 0x19e00, 0x300
ROM = {ROMBASE + i: IMG[ROMBASE - 0x8000 + i] for i in range(ROMLEN)}
T1, T2, T5, T3, T4 = 0x19eb8, 0x19ec8, 0x19ea8, 0x19ed8, 0x1a018


def rom(a):
    return IMG[a - 0x8000]


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def rb(m, a, n):
    return [m.get(a + j, 0) for j in range(n)]


def drive(pc, regs, mem, A):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=3000)
        if pc == DONE:
            return evs, r
        nm = CALL[pc]
        ret = 0
        if nm == "c7e8":
            evs.append(nm)
            ret = A["c7e8"]
            mem[r["a0"]] = A["c7out"]
        elif nm == "send":
            evs.append((nm, tuple(rb(mem, r["a0"], 12))))
        else:
            evs.append(nm)
        regs = dict(r, a0=ret)
        pc = r["ra"]


def SETM(b, mask, val):
    return ((b & ~mask) | val) & 255


def model(m, P_, gp227, cfg, kind, ca, cb, A, exp):
    ch = 0
    gate = (cfg[7] & 48) == 32 and ((kind - 1) & 255) > 1 and (ca & 2) and (cb & 48) == 48

    def send():
        exp.append(("send", tuple(m)))

    if kind == 6 or ((kind - 9) & 255) <= 1:
        a3 = P_[8]
        if not a3:
            return
        a5 = (m[4] + 1) & 15
        m[4] = a5
        a4 = P_[7]
        if a4 in (4, 2):
            m[3] = rom(T2 + a5); m[5] = 0xe2; m[6] = 114
        elif a4 in (6, 8):
            m[3] = rom(T1 + a5); m[5] = 0xd6; m[6] = 109
        P_[8] = (a3 - 1) & 255
        send()
        return
    exp_a02e = bool(m[4] & 192)
    if exp_a02e:
        exp.append("a02e")
    if P_[6]:
        m[4] = SETM(m[4], 192, (P_[6] << 6) & 255); P_[6] = 0; ch = 1
    if P_[8]:
        m[5] = SETM(m[5], 15, P_[7] & 15); P_[8] = (P_[8] - 1) & 255; ch = 1
    exp.append("c7e8")
    ch = A["c7out"]
    r = A["c7e8"]
    a5 = 0
    if r:
        if gate:
            gp227[0] = 15; a5 = 1
        else:
            m[4] = SETM(m[4], 48, int(r == 1) << 4); a5 = 0
    else:
        a4 = m[4] & 48
        a5 = gp227[0]
        if a4 != 16:
            if not a5:
                a5 = 0
            else:
                a5 = (a5 + 1) & 255
                if a5 > 14:
                    gp227[0] = 0; a5 = 1
                else:
                    gp227[0] = a5; a5 = 0
        else:
            if a5 > 4:
                if a5 != 5:
                    gp227[0] = 5
                a5 = 0
            elif gate:
                gp227[0] = 5; a5 = 1
            else:
                a5 = 0
    if P_[0]:
        P_[0] = 0
        if gate:
            a5 = 99
    if a5:
        m[4] = SETM(m[4], 48, 32)
        nib = (m[4] + 1) & 15
        m[4] = SETM(m[4], 15, nib)
        m[3] = rom(T5 + nib)
        send()
        return
    if not ch:
        return
    nib = (m[4] + 1) & 15
    m[4] = SETM(m[4], 15, nib)
    hi, mid = m[4] & 192, m[4] & 48
    if hi:
        m[3] = rom(T4 + ((((m[4] >> 6) + (3 if mid else 0)) << 4) + nib))
    else:
        m[3] = rom(T3 + ((((10 if mid else 0) + (m[5] & 15)) << 4) + nib))
    send()


random.seed(42)
n = 0
kinds = {}
for _ in range(200000):
    cfgp = 0x20500000
    mem = dict(ROM)
    mem.update({GP + 84: cfgp & 255, GP + 85: (cfgp >> 8) & 255, GP + 86: (cfgp >> 16) & 255, GP + 87: cfgp >> 24})
    for i in range(16):
        mem[cfgp + i] = random.randrange(256)
    mem[cfgp + 7] = random.choice([0x20, 0x20, 0x30, random.randrange(256)])
    mem[GP + 357] = random.choice([6, 9, 10, 0, 3, 11, 5, 1, 2])
    mem[CA] = random.choice([2, 3, random.randrange(256)])
    mem[CB] = random.choice([0x30, 0x3f, random.randrange(256)])
    for k in range(9):
        mem[P + k] = random.choice([0, 0, 1, 2, 3, 4, 5, 6, 7, 8, random.randrange(256)])
    mem[P + 8] = random.choice([0, 1, 2, 5])
    mem[P + 7] = random.choice([2, 4, 6, 8, 3, 9, random.randrange(256)])
    mem[GP + 227] = random.choice([0, 1, 4, 5, 6, 14, 15, random.randrange(256)])
    msg = 0x20700000
    f = [random.randrange(256) for _ in range(12)]
    for i, b in enumerate(f):
        mem[msg + i] = b
    A = {"c7e8": random.choice([0, 1, 2]), "c7out": random.choice([0, 1])}
    m0 = dict(mem)
    mm = list(f)
    P_ = [g(m0, P + k) for k in range(9)]
    gp = [g(m0, GP + 227)]
    cfg = [g(m0, cfgp + i) for i in range(16)]
    kind, ca, cb = g(m0, GP + 357), g(m0, CA), g(m0, CB)
    evs, r = drive(0xc94e, {"a0": msg, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem, A)
    exp = []
    model(mm, P_, gp, cfg, kind, ca, cb, A, exp)
    assert evs == exp, (kind, P_, [(a, b) for a, b in zip(evs, exp) if a != b][:2], len(evs), len(exp))
    assert [g(mem, P + k) for k in range(9)] == P_ and g(mem, GP + 227) == gp[0] and rb(mem, msg, 12) == mm
    key = "B" if kind == 6 or ((kind - 9) & 255) <= 1 else "A"
    kinds[key] = kinds.get(key, 0) + 1
    n += 1
res = {"cases": n, "paths": kinds}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
