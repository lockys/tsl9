import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; FILL = 0x4c000; B6A = 0x2000bf6a; B6E = 0x2000bf6e; B80 = 0x2000bf80
CALL = {0x13c4e: "changed", FILL: "fill", 0x82a8: "rec", 0x12a08: "send", 0xf82c: "f82c"}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def rb(m, a, n):
    return [m.get(a + j, 0) for j in range(n)]


def drive(pc, regs, mem, rec):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=2000)
        if pc == DONE:
            return evs, r
        nm = CALL[pc]
        a = [r[x] for x in ("a0", "a1", "a2")]
        if nm == "fill":
            evs.append((nm, a[0], a[1], a[2]))
        elif nm == "rec":
            evs.append((nm, a[0], a[1]))
            for j, b in enumerate(rec):
                mem[a[2] + j] = b
        elif nm == "send":
            evs.append((nm, tuple(rb(mem, a[0], 12))))
        else:
            evs.append(nm)
        regs = dict(r, a0=0)
        pc = r["ra"]


random.seed(50)
n = 0
kinds = set()
for _ in range(100000):
    mem = {0x40048: FILL & 255, 0x40049: (FILL >> 8) & 255, 0x4004a: 4}
    put(mem, GP + 244, random.getrandbits(16), 2)
    put(mem, GP + 246, random.getrandbits(16), 2)
    put(mem, GP + 248, random.getrandbits(16), 2)
    put(mem, GP + 250, random.getrandbits(16), 2)
    put(mem, GP + 252, random.getrandbits(32), 4)
    put(mem, GP + 256, random.getrandbits(32), 4)
    for k in range(4):
        mem[B6A + k] = random.choice([2, 2, 2, 1, 0])
    mem[B6E] = random.randrange(256)
    mem[B80] = random.choice([0, 1, 5, 18, 19, 20, 24, 25, 26, 27, random.randrange(256)])
    msg = 0x20700000
    f = [random.randrange(256) for _ in range(12)]
    for i, b in enumerate(f):
        mem[msg + i] = b
    kind = random.choice(["pack", "pack", "pack", "addr", "clr", "two", "c20", "c21", "c22", "c23", "snd", "cmd", "cmd"])
    kinds.add(kind)
    entry = {"pack": 0xd69c, "addr": 0xd754, "clr": 0xd75a, "two": 0xd76c, "c20": 0xd7a4, "c21": 0xd7b0, "c22": 0xd7bc, "c23": 0xd7c8, "snd": 0xd7d4, "cmd": 0xd810}[kind]
    if kind == "pack" and random.random() < .5:
        v1 = (f[4] >> 4) | ((f[5] & 63) << 4); v2 = (f[6] << 2) | (f[5] >> 6)
        v3 = ((f[8] & 3) << 8) | f[7]; v4 = ((f[9] & 15) << 6) | (f[8] >> 2)
        for k, v in enumerate((v1, v2, v3, v4)):
            if random.random() < .8:
                put(mem, GP + 244 + 2 * k, v, 2)
    rec = [random.randrange(256) for _ in range(12)]
    rec[2] = random.choice([0, 4])
    s0 = random.choice([0, 1, 5])
    m0 = dict(mem)
    evs, r = drive(entry, {"a0": msg if kind == "pack" else s0, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem, rec)
    exp = []
    fl = [g(m0, GP + 244 + 2 * k, 2) for k in range(4)]
    w0, w1 = g(m0, GP + 252, 4), g(m0, GP + 256, 4)
    code, cmd = g(m0, B6E), g(m0, B80)

    def send2(sv):
        exp.append(("rec", 1, 8))
        if rec[2]:
            rr = list(rec)
            rr[3] = (rr[3] | (int(sv == 0) + 1)) & 255
            exp.append(("send", tuple(rr)))
            exp.append(("send", tuple(rr)))

    if kind == "pack":
        v = [(f[4] >> 4) | ((f[5] & 63) << 4), (f[6] << 2) | (f[5] >> 6), ((f[8] & 3) << 8) | f[7], ((f[9] & 15) << 6) | (f[8] >> 2)]
        if fl != v:
            fl = v
            a = (w0 & 0xfffffc00) | v[0]
            a = (a & 0xfff003ff) | (v[1] << 10)
            a = (a & 0xc00fffff) | (v[2] << 20)
            a = ((((a << 2) & 0xffffffff) >> 2) | (v[3] << 30)) & 0xffffffff
            w0 = a
            w1 = (w1 & 0xffffff00) | (v[3] >> 2)
            exp = ["changed"]
    elif kind == "addr":
        assert r["a0"] == GP + 252
    elif kind == "clr":
        exp = [("fill", GP + 252, 0, 5)]
    elif kind == "two":
        assert r["a0"] == int(all(g(m0, B6A + k) == 2 for k in range(4)))
    elif kind in ("c20", "c21", "c22", "c23"):
        code = {"c20": 20, "c21": 21, "c22": 22, "c23": 23}[kind]
    elif kind == "snd":
        send2(s0)
    else:
        if cmd == 24:
            send2(0)
        elif cmd > 24:
            if cmd == 25:
                exp.append("f82c")
            elif cmd == 26:
                send2(1)
        elif ((cmd - 1) & 255) <= 18:
            code = cmd
        cmd = 0
    assert evs == exp, (kind, evs, exp)
    got = [g(mem, GP + 244 + 2 * k, 2) for k in range(4)]
    assert got == fl and (g(mem, GP + 252, 4), g(mem, GP + 256, 4)) == (w0, w1) and (g(mem, B6E), g(mem, B80)) == (code, cmd), kind
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
