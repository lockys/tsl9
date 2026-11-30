import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; CFG = 0x20500000; MSG = 0x20700000; FILL = 0x4c000; V = 0x2000bfa8
SUM, SEND, C4E, TMR, B6A8, BD6E, CC8C, F688, F6BA, REST = 0xed00, 0x12a08, 0x13c4e, 0x9124, 0xb6a8, 0xbd6e, 0xcc8c, 0xf688, 0xf6ba, 0x1016e
BASE = {SUM, SEND, C4E, TMR, B6A8, BD6E, CC8C, F688, F6BA, FILL}
GOFF = [300, 301, 302, 304, 305, 306, 307, 354]


def gm(m, a, k):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def sx(v, bits):
    v &= (1 << bits) - 1
    return (v - (1 << bits)) & M if v >> (bits - 1) else v


def drive(pc, regs, mem, stops, A):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *stops}, limit=3000)
        if pc == DONE:
            return evs, r
        a = [r[x] for x in ("a0", "a1", "a2", "a3")]
        ret = 0x6666
        if pc == SUM:
            evs.append(("sum", a[1], tuple(mem.get(a[0] + i, 0) for i in range(12))))
            ret = A["sum"]
        elif pc == SEND: evs.append(("send", tuple(mem.get(a[0] + i, 0) for i in range(12))))
        elif pc == C4E: evs.append(("changed",))
        elif pc == TMR: evs.append(("timer", *a))
        elif pc == B6A8:
            evs.append(("b6a8",))
            ret = A["b6a8"]
        elif pc == BD6E: evs.append((pc, a[0]))
        elif pc in (CC8C, F688, F6BA): evs.append((pc, a[0], a[1]))
        elif pc == REST: evs.append(("restore",))
        else: evs.append(("fill", a[0], a[1], a[2]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


ENTRIES = [0xff56] * 4 + [0xffa4] * 4 + [0x10022, 0x10032, 0x10044, 0x10044, 0x1008a, 0x10096, 0x10096, 0x100c8, 0x100d6,
                                         0x100f6, 0x10100, 0x10100, 0x10130, 0x10158, 0x10276] + [0x1016e] * 3 + [0x101de] * 4
random.seed(64)
n = 0
seen = set()
for _ in range(200000):
    mem = {0x40048: FILL & 255, 0x40049: (FILL >> 8) & 255, 0x4004a: 4, 0x4004b: 0}
    put(mem, GP + 84, CFG, 4)
    c = [random.choice([0, 0, 0xff, random.randrange(256)]) for _ in range(8)]
    for i, b in enumerate(c):
        mem[CFG + i] = b
    g = {o: random.choice([0, 0, 1, 1, 2, 3, 4, 5]) for o in GOFF}
    g[354] = random.choice([0, 1])
    for o, v in g.items():
        mem[GP + o] = v
    k357 = random.choice([0, 6, 7, 8, 9])
    mem[GP + 357] = k357
    f = [random.randrange(256) for _ in range(12)]
    f[4] = random.choice([f[4], f[4] & 15, 0xff])
    if random.random() < 0.2:
        f[3:7] = [0xff] * 4
    A = {"sum": random.choice([f[3], f[3], random.randrange(256)]), "b6a8": random.choice([0, 0, 1])}
    for i, b in enumerate(f):
        mem[MSG + i] = b
    vals = [random.randrange(256) for _ in range(12)]
    entry = random.choice(ENTRIES)
    if entry in (0x10044, 0x10096, 0x100d6, 0x10100) and random.random() < 0.4:   # make "unchanged" reachable
        raw = f[3] | f[4] << 8 | f[5] << 16 | f[6] << 24
        vals[0:4] = list((raw // 100).to_bytes(4, "little"))
        vals[4:6] = list((sx(raw, 14) & 0xffff).to_bytes(2, "little"))
        vals[6:8] = vals[8:10] = list((sx(raw, 11) & 0xffff).to_bytes(2, "little"))
        vals[10] = f[4] & 1
    for i, b in enumerate(vals):
        mem[V + i] = b
    seen.add(entry)
    a0 = random.choice([0, 1, 2, 3, 4, 5])
    a1 = random.choice([0, 1])
    exp = []
    ret = None
    stops = set(BASE)
    regs = {"a0": a0, "a1": a1, "sp": 0x30000000, "gp": GP, "ra": DONE}
    if entry in (0xff56, 0xffa4, 0x10044, 0x10096, 0x100d6, 0x10100):
        regs["a0"] = MSG
    raw = f[3] | f[4] << 8 | f[5] << 16 | f[6] << 24
    if entry == 0xff56:
        if not g[354] and f[4] <= 15:
            exp.append(("sum", 0, tuple(f)))
            if f[3] == A["sum"]:
                g[302] = (g[302] + 1) & 255
                if g[302] > 4:
                    g[302] = 0; g[354] = 1
    elif entry == 0xffa4:
        if g[301] and g[354]:
            f[4] = ((f[4] + 1) & 15) | {1: 16, 2: 32, 3: 128, 4: 64}.get(g[300], 0)
            exp.append(("sum", 0, tuple(f)))
            f[3] = A["sum"]
            g[301] -= 1
            exp.append(("send", tuple(f)))
    elif entry == 0x10022:
        g[300] = a0; g[301] = 10 if a1 else 1
    elif entry == 0x10032: exp.append(("fill", GP + 300, 0, 3))
    elif entry == 0x10044:
        if raw != M and vals[0:4] != list((raw // 100).to_bytes(4, "little")):
            vals[0:4] = list((raw // 100).to_bytes(4, "little"))
            exp.append(("changed",))
    elif entry == 0x1008a: ret = int.from_bytes(bytes(vals[0:4]), "little")
    elif entry == 0x10096:
        nv = list((sx(raw, 14) & 0xffff).to_bytes(2, "little"))
        if vals[4:6] != nv:
            vals[4:6] = nv
            exp.append(("changed",))
    elif entry == 0x100c8: ret = sx(int.from_bytes(bytes(vals[4:6]), "little"), 16)
    elif entry == 0x100d6:
        if vals[10] != (f[4] & 1):
            vals[10] = f[4] & 1
            exp.append(("changed",))
    elif entry == 0x100f6: ret = vals[10]
    elif entry == 0x10100:
        idx = a1
        nv = list((sx(raw, 11) & 0xffff).to_bytes(2, "little"))
        if vals[6 + 2 * idx:8 + 2 * idx] != nv:
            vals[6 + 2 * idx:8 + 2 * idx] = nv
            exp.append(("changed",))
    elif entry == 0x10130:
        idx = a0 & 1
        regs["a0"] = idx
        ret = 0 if k357 in (7, 8) else sx(int.from_bytes(bytes(vals[6 + 2 * idx:8 + 2 * idx]), "little"), 16)
    elif entry == 0x10158: exp.append(("fill", V, 0, 12))
    elif entry == 0x10276: exp.append(("fill", GP + 304, 0, 4))
    elif entry == 0x1016e:
        exp.append(("b6a8",))
        if A["b6a8"]:
            exp.append(("timer", 0x1016e, 0, 100, 0))
        else:
            if g[304]: g[304] = 0; exp.append((BD6E, 0))
            if g[305]: g[305] = 0; exp.append((CC8C, 0, 0))
            if g[306]: g[306] = 0; exp.append((F688, 0, 0))
            if g[307]: g[307] = 0; exp.append((F6BA, 0, 0))
    else:
        stops.add(REST)
        if a0 == 0 and (c[3] & 0xc0): g[304] = 1; exp += [(BD6E, 1), ("restore",)]
        elif a0 == 1 and (c[1] & 3): g[305] = 1; exp += [(CC8C, 1, 0), ("restore",)]
        elif a0 == 2 and (c[6] & 32): g[306] = 1; exp += [(F688, 1, 1), ("restore",)]
        elif a0 == 3 and (c[7] & 64): g[307] = 1; exp += [(F6BA, 1, 1), ("restore",)]
    evs, r = drive(entry, regs, mem, stops, A)
    assert evs == exp, (hex(entry), evs, exp)
    if ret is not None:
        assert r["a0"] == ret, (hex(entry), hex(r["a0"]), hex(ret))
    assert {o: mem[GP + o] for o in GOFF} == g, (hex(entry), g)
    assert [mem[V + i] for i in range(12)] == vals and [mem[MSG + i] for i in range(12)] == f, hex(entry)
    n += 1
assert seen == set(ENTRIES)
res = {"cases": n, "entries_covered": len(seen)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
