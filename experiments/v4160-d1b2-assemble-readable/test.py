import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; V = 0x2000bf48; COPY = 0x4c000; FILL = 0x4c010
IMG = (pathlib.Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
ROM = {0x1a0d8 + i: IMG[0x1a0d8 - 0x8000 + i] for i in range(8)}
CALL = {COPY: "copy", FILL: "fill", 0x12ad0: "r12ad0", 0x13d48: "notify", 0x12a08: "send", 0x9792: "r9792", 0x167a6: "event"}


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
        if nm == "copy":
            data = rb(mem, a[1], a[2])
            for j, b in enumerate(data):
                mem[a[0] + j] = b
            evs.append((nm, a[0], a[1], a[2]))
        elif nm == "fill":
            evs.append((nm, a[0], a[1], a[2]))
        elif nm == "send":
            evs.append((nm, tuple(rb(mem, a[0], 12))))
        elif nm in ("r12ad0", "notify", "r9792", "event"):
            evs.append((nm, a[0]))
        regs = dict(r, a0=0)
        pc = r["ra"]


random.seed(47)
n = 0
kinds = set()
for _ in range(100000):
    mem = dict(ROM)
    mem[0x40048] = FILL & 255; mem[0x40049] = (FILL >> 8) & 255; mem[0x4004a] = 4
    mem[0x4004c] = COPY & 255; mem[0x4004d] = (COPY >> 8) & 255; mem[0x4004e] = 4
    for k in range(0x20):
        mem[V + k] = random.choice([0, 0, 1, 2, random.randrange(256)])
    mem[V] = random.choice([0, 0, 1])
    mem[GP + 236] = random.choice([0, 1, 2, 3, 4])
    msg = 0x20700000
    f = [random.randrange(256) for _ in range(12)]
    f[3] = random.choice([16, 17, 18, 5, f[3]])
    if random.random() < .3:
        f[3] |= 0x04
    for i, b in enumerate(f):
        mem[msg + i] = b
    kind = random.choice(["asm", "asm", "asm", "clr", "sfm", "sset", "nz", "nz2", "ffm", "pend", "pset", "fnz"])
    kinds.add(kind)
    entry = {"asm": 0xd1b2, "clr": 0xd272, "sfm": 0xd288, "sset": 0xd2ee, "nz": 0xd314, "nz2": 0xd322, "ffm": 0xd332, "pend": 0xd378, "pset": 0xd3c6, "fnz": 0xd3e8}[kind]
    a0 = random.choice([0, 1, 2, 5]) if kind in ("sset", "pset") else msg
    m0 = dict(mem)
    w = {k: g(m0, V + k) for k in range(0x20)}
    gg = g(m0, GP + 236)
    evs, r = drive(entry, {"a0": a0, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem)
    exp = []
    m = list(f)
    s16 = lambda: w[0x14] | (w[0x15] << 8)
    if kind == "asm":
        if w[0]:
            exp.append(("r12ad0", 1))
        elif gg == 0:
            if m[3] != 16:
                gg = 0
            else:
                gg = 1
                exp.append(("copy", V + 1, msg + 8, 3))
                for j in range(3):
                    w[1 + j] = m[8 + j]
        elif gg == 1:
            if m[3] != 17:
                gg = 0
            else:
                gg = 2
                exp.append(("copy", V + 4, msg + 4, 7))
                for j in range(7):
                    w[4 + j] = m[4 + j]
        elif gg == 2 and m[3] == 18:
            gg = 3
            exp.append(("copy", V + 0xb, msg + 4, 7))
            for j in range(7):
                w[0xb + j] = m[4 + j]
            w[0] = 1
        else:
            gg = 0
    elif kind == "clr":
        exp = [("fill", V, 0, 19)]
    elif kind == "sfm":
        bit = ((m[2] | (m[3] << 8)) >> 10) & 1
        if w[0x15] != bit:
            w[0x15] = bit
            exp.append(("notify", 0))
        if w[0x14] and not bit:
            exp.append(("copy", msg + 3, 0x1a0d8, 3))
            for j in range(3):
                m[3 + j] = IMG[0x1a0d8 - 0x8000 + j]
            exp.append(("send", tuple(m)))
    elif kind == "sset":
        w[0x14] = a0
        exp += [("r9792", int((w[0x14] | (w[0x15] << 8)) != 0)), ("notify", 0)]
    elif kind == "nz":
        assert r["a0"] == int(s16() != 0)
    elif kind == "nz2":
        assert r["a0"] == int(s16() != 0) << 1
    elif kind == "ffm":
        bit = ((m[2] | (m[3] << 8)) >> 14) & 1
        if w[0x17] != bit:
            w[0x17] = bit
            exp.append(("event", int(bit == 0) + 102))
            if s16():
                w[0x14] = 0
                exp += [("r9792", int((w[0x14] | (w[0x15] << 8)) != 0)), ("notify", 0)]
            exp.append(("notify", 0))
    elif kind == "pend":
        a4 = w[0x16]
        if a4:
            m[3] = (m[3] & ~3 & 255) | (a4 & 3)
            if a4 == 2:
                m[6] |= 0x80
            w[0x16] = 0
            exp += [("send", tuple(m)), ("send", tuple(m))]
    elif kind == "pset":
        exp.append(("r9792", a0))
        w[0x16] = int(a0 == 0) + 1
    else:
        assert r["a0"] == int(w[0x17] != 0)
    assert evs == exp, (kind, evs, exp)
    assert {k: g(mem, V + k) for k in range(0x20)} == w and g(mem, GP + 236) == gg and rb(mem, msg, 12) == m, kind
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
