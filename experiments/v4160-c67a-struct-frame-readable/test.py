import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; FILL = 0x4c000; COPY = 0x4c010; FB = 0x2000c290; BF26 = 0x2000bf26
CALL = {FILL: "fill", COPY: "copy", 0x12a08: "send", 0xfaf8: "faf8", 0x82a8: "rec"}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def rb(m, a, n):
    return [m.get(a + j, 0) for j in range(n)]


def drive(pc, regs, mem, recdata):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=2000)
        if pc == DONE:
            return evs, r
        nm = CALL[pc]
        a = [r[x] for x in ("a0", "a1", "a2")]
        if nm == "fill":
            evs.append((nm, a[0], a[1], a[2]))
        elif nm == "copy":
            evs.append((nm, a[0], a[1], a[2]))
            data = rb(mem, a[1], a[2])
            for j, b in enumerate(data):
                mem[a[0] + j] = b
        elif nm == "send":
            evs.append((nm, tuple(rb(mem, a[0], 12))))
        elif nm == "rec":
            evs.append((nm, a[0], a[1]))
            for j, b in enumerate(recdata):
                mem[a[2] + j] = b
        else:
            evs.append(nm)
        regs = dict(r, a0=0)
        pc = r["ra"]


def apply_model(w0, w1, f, exp):
    if not ((w0 >> 9) & 1):
        return
    a3 = 0
    if (w0 >> 10) & 63:
        v = ((w1 & 255) << 16) | (w0 >> 16)
        f[4], f[5], f[6] = v & 255, (v >> 8) & 255, (v >> 16) & 255
        a3 = 1
    val = (w1 >> 8) & 31
    if not val:
        if not a3:
            return
    else:
        if val <= 10:
            lo = ((f[7] & 127) + val * 10) & 255
            lo = min(lo, 100)
        elif val <= 20:
            lo = (val - 10) * 10
        else:
            lo = 0
        f[7] = (lo & 127) | (f[7] & 128)
    if not f[2]:
        return
    f[8] = (f[8] & ~3 & 255) | ((w1 >> 13) & 3)
    exp.append(("send", tuple(f)))


random.seed(40)
n = 0
kinds = set()
for _ in range(80000):
    mem = {0x40048: FILL & 255, 0x40049: (FILL >> 8) & 255, 0x4004a: 4, 0x4004c: COPY & 255, 0x4004d: (COPY >> 8) & 255, 0x4004e: 4}
    cfgp = 0x20500000
    put(mem, GP + 84, cfgp, 4)
    for i in range(4):
        mem[cfgp + i] = random.randrange(256)
    w0, w1 = random.getrandbits(32), random.getrandbits(32)
    if random.random() < .6:
        w0 |= 1 << 9
    if random.random() < .2:
        w0 &= ~(63 << 10)
    if random.random() < .2:
        w1 &= ~(31 << 8)
    put(mem, GP + 220, w0, 4)
    put(mem, GP + 224, w1 & 0xffffff | (random.randrange(256) << 24), 4)
    w1 = g(mem, GP + 224, 4)
    f = [random.randrange(256) for _ in range(12)]
    if random.random() < .7:
        f[2] = random.randrange(1, 256)
    for i, b in enumerate(f):
        mem[FB + i] = b
    src = 0x20700000
    s7 = [random.randrange(256) for _ in range(7)]
    for i, b in enumerate(s7):
        mem[src + i] = b
    kind = random.choice(["clr", "apply", "set", "rclr", "flag"])
    kinds.add(kind)
    recdata = [random.randrange(256) for _ in range(12)]
    recdata[2] = random.choice([0, 3])
    m0 = dict(mem)
    exp = []
    entry = {"clr": 0xc67a, "apply": 0xc6a8, "set": 0xc776, "rclr": 0xc798, "flag": 0xc7aa}[kind]
    v = random.choice([0, 1, 5])
    evs, r = drive(entry, {"a0": FB if kind == "apply" else (src if kind == "set" else v), "sp": 0x30000000, "gp": GP, "ra": DONE}, mem, recdata)
    fr = list(f)
    if kind == "clr":
        exp = [("fill", 0x2000bf18, 0, 12), ("fill", GP + 208, 0, 8)]
    elif kind == "apply":
        apply_model(w0, w1, fr, exp)
    elif kind == "set":
        exp = [("copy", GP + 220, src, 7)]
        nw0 = (g(m0, GP + 220, 4) & ~0xffffffff) | sum(s7[j] << (8 * j) for j in range(4))
        nw1 = (w1 & ~0xffffff) | sum(s7[4 + j] << (8 * j) for j in range(3))
        apply_model(nw0, nw1, fr, exp)
    elif kind == "rclr":
        exp = [("fill", GP + 220, 0, 7)]
    else:
        assert g(mem, BF26) == v
        if v == 0:
            exp.append("faf8")
            if g(m0, cfgp + 1) & 4:
                exp.append(("rec", 1, 8))
                if recdata[2]:
                    exp.append(("send", tuple(recdata)))
    assert evs == exp, (kind, evs, exp)
    if kind in ("apply", "set"):
        assert rb(mem, FB, 12) == fr
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
