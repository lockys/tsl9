import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; CODE = 0x2000bf6e; CMD = 0x2000bf80; BIT = 0x2000bf68
IMG = (pathlib.Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
ROM = {0x1a0dc + i: IMG[0x1a0dc - 0x8000 + i] for i in range(96)}
CALL = {0x12a08: "send", 0x9124: "timer", 0x10402: "metric", 0xf822: "f822", 0xf818: "f818", 0xd810: "disp", 0x9454: "pset", 0x9508: "p0"}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def rb(m, a, n):
    return [m.get(a + j, 0) for j in range(n)]


def drive(pc, regs, mem, A):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=2000)
        if pc == DONE:
            return evs, r
        nm = CALL[pc]
        a = [r[x] for x in ("a0", "a1", "a2", "a3")]
        ret = 0
        if nm == "send":
            evs.append((nm, tuple(rb(mem, a[0], 12))))
        elif nm == "timer":
            evs.append((nm, *a))
        elif nm in ("metric", "f822"):
            evs.append(nm)
            ret = A[nm]
        else:
            evs.append((nm, a[0]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


def SETM(b, mask, val):
    return ((b & ~mask) | (val & mask)) & 255


def class3(v):
    return 6 if v == 1 else 3 if v == 0 else 2 + int(((v - 3) & 255) > 1)


random.seed(54)
n = 0
kinds = set()
codes = set()
for _ in range(120000):
    mem = dict(ROM)
    mem[GP + 357] = random.choice([7, 8, 7, 0, 3, 9])
    mem[CODE] = random.choice(list(range(0, 27)) + [200])
    for k in range(1, 6):
        mem[CODE + k] = random.choice([0, 1, 2, 3, 4, 5, 9])
    mem[CMD] = random.choice([0, 0, 5, 24])
    mem[BIT] = random.randrange(2)
    msg = 0x20700000
    f = [random.randrange(256) for _ in range(12)]
    for i, b in enumerate(f):
        mem[msg + i] = b
    kind = random.choice(["apply"] * 6 + ["sched", "req", "bit", "r25"])
    kinds.add(kind)
    entry = {"apply": 0xdbcc, "sched": 0xde82, "req": 0xdea0, "bit": 0xdee2, "r25": 0xdeec}[kind]
    A = {"metric": random.choice([0, 0, 4]), "f822": random.choice([0, 1])}
    v = random.choice([0, 7, 300])
    m0 = dict(mem)
    c, sel, kv, cmd = g(m0, CODE), [g(m0, CODE + k) for k in range(1, 6)], g(m0, GP + 357), g(m0, CMD)
    evs, r = drive(entry, {"a0": msg if kind == "apply" else v, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem, A)
    exp = []
    m = list(f)
    k78 = ((kv - 7) & 255) <= 1

    def kclass(x, cb):
        if not k78:
            exp.append(("timer", cb, 0, 250, 0))
            return 3
        return class3(x)

    def karm(cb):
        if not k78:
            exp.append(("timer", cb, 0, 250, 0))
        return 3

    if kind == "apply":
        if c:
            codes.add(c)
            if c == 1: rr = kclass(sel[0], 0xd7a4); m[3] = SETM(m[3], 0xe0, rr << 5)
            elif c == 2: m[3] = SETM(m[3], 0xe0, 0xc0)
            elif c == 3: rr = karm(0xd7a4); m[3] = SETM(m[3], 0xe0, rr << 5)
            elif c == 4: rr = kclass(sel[1], 0xd7b0); m[4] = SETM(m[4], 7, rr)
            elif c == 5: m[4] = SETM(m[4], 7, 6)
            elif c == 6: rr = karm(0xd7b0); m[4] = SETM(m[4], 7, rr)
            elif c == 7: rr = kclass(sel[2], 0xd7bc); m[4] = SETM(m[4], 0x38, rr << 3)
            elif c == 8: m[4] = SETM(m[4], 0x38, 0x30)
            elif c == 9: rr = karm(0xd7bc); m[4] = SETM(m[4], 0x38, rr << 3)
            elif c == 10: rr = kclass(sel[3], 0xd7c8); m[4] = SETM(m[4], 0xc0, rr << 6); m[5] = SETM(m[5], 1, rr >> 2)
            elif c == 11: m[4] = SETM(m[4], 0xc0, 0x80); m[5] |= 1
            elif c == 12: rr = karm(0xd7c8); m[4] = SETM(m[4], 0xc0, rr << 6); m[5] = SETM(m[5], 1, rr >> 2)
            elif c == 13: m[3] = SETM(m[3], 0xe0, 0xc0); m[4] = 0xb6; m[5] = SETM(m[5], 15, 13)
            elif c == 14: m[3] = SETM(m[3], 0xe0, 0x60); m[4] = 0xdb; m[5] = SETM(m[5], 1, 0)
            elif c == 15: m[3] = SETM(m[3], 0xe0, 0x40); m[4] = 0x92; m[5] = SETM(m[5], 15, 4)
            elif c in (16, 17):
                rr = class3(sel[2]) if k78 else 3
                if c == 16: m[4] = SETM(m[4], 7, rr)
                m[4] = ((m[4] & 7) | ((rr & 7) << 3) | ((rr & 3) << 6)) & 255
                m[5] = SETM(m[5], 1, rr >> 2)
            elif c == 18: m[4] = SETM(m[4], 0xf8, 0xb0); m[5] |= 1
            elif c == 19: m[4] = (m[4] & 0xc7) | 0xd8; m[5] = SETM(m[5], 1, 0)
            elif c == 20: m[3] = SETM(m[3], 0xe0, 0x60)
            elif c == 21: m[4] = SETM(m[4], 7, 3)
            elif c == 22: m[4] = SETM(m[4], 0x38, 0x18)
            elif c == 23: m[4] |= 0xc0; m[5] = SETM(m[5], 1, 0)
            elif c == 24: m[5] = SETM(m[5], 14, class3(sel[4]) << 1)
            c = 0
            exp.append(("send", tuple(m)))
    elif kind == "sched":
        if cmd:
            exp.append(("timer", 0xd810, 0, v, 0))
    elif kind in ("req", "r25"):
        vv = 25 if kind == "r25" else v
        exp.append("metric")
        if A["metric"]:
            exp.append(("p0", 0))
        else:
            cmd = vv & 255
            exp.append("f822")
            exp.append(("disp", 0) if A["f822"] else ("f818", 2))
            exp.append(("pset", 1))
    else:
        assert r["a0"] == g(m0, BIT)
    assert evs == exp, (kind, c, evs, exp)
    assert g(mem, CODE) == c and g(mem, CMD) == cmd and rb(mem, msg, 12) == m, kind
    n += 1
res = {"cases": n, "kinds": sorted(kinds), "codes_covered": len(codes)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
