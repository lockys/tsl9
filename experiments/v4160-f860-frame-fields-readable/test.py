import random, json, pathlib, sys, re
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; CFG = 0x20500000; MSG = 0x20700000; FILL = 0x4c000
IMG = (here.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
ROM = {a: IMG[a - 0x8000] for a in range(0x1ab50, 0x1ab60)}
T1, T2 = list(IMG[0x1ab50 - 0x8000:0x1ab58 - 0x8000]), list(IMG[0x1ab58 - 0x8000:0x1ab60 - 0x8000])
src = (here / "frame_fields.c").read_text()
for name, t in (("FF_LEVEL_5", T1), ("FF_THRESHOLD", T2)):
    assert [int(x) for x in re.search(r"const uint8_t " + name + r"\[8\]\s+= \{([^}]*)\}", src)[1].split(",")] == t
CHG, C4E, SUM, SEND, REP, D052, P0, FD6A = 0x13d48, 0x13c4e, 0xed00, 0x12a08, 0x9792, 0xd052, 0x9508, 0xfd6a
STOPS = {CHG, C4E, SUM, SEND, REP, D052, P0, FD6A, FILL}
OFF = list(range(276, 287))


def drive(pc, regs, mem, A):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=3000)
        if pc == DONE:
            return evs, r
        a = [r[x] for x in ("a0", "a1", "a2")]
        ret = 0x4444
        if pc == SEND: evs.append(("send", a[0], tuple(mem.get(a[0] + i, 0) for i in range(12))))
        elif pc == SUM:
            evs.append(("sum", a[0], a[1], tuple(mem.get(a[0] + i, 0) for i in range(12))))
            ret = A["sum"]
        elif pc == D052:
            evs.append(("d052",))
            ret = A["d052"]
        elif pc == C4E: evs.append(("c4e",))
        elif pc == FILL: evs.append(("fill", *a))
        else: evs.append(({CHG: "changed", REP: "report", P0: "p0", FD6A: "fd6a"}[pc], a[0]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


def bit(b, n, on):
    return (b & ~(1 << n) & 255) | ((on & 1) << n)


GET = {0xf992: 277, 0xfa2a: 278, 0xfa36: 279, 0xfaf2: 286}
ENTRIES = [0xf860] * 8 + [0xfa7c] * 4 + [0xf97c, 0xf998, 0xf9a4, 0xf9a4, 0xf9ec, 0xf9ec, 0xfa24, 0xfa30, 0xfa3c, 0xfa4a,
                                         0xfa50, 0xfa62, 0xfae6, 0xfaf8, 0xfafe, 0xfb0c] + list(GET)
random.seed(62)
n = 0
seen = set()
sent = 0
for _ in range(200000):
    mem = dict(ROM)
    mem.update({0x40048: FILL & 255, 0x40049: (FILL >> 8) & 255, 0x4004a: 4, 0x4004b: 0})
    for j in range(4):
        mem[GP + 84 + j] = (CFG >> (8 * j)) & 255
    c = [random.choice([0, 0, random.randrange(256)]) for _ in range(4)]
    for i, b in enumerate(c):
        mem[CFG + i] = b
    g = {o: random.choice([0, 0, 1, 1, 2, 3]) for o in OFF}
    g[280] = random.choice([0, 0, 1, 2, 3])
    for o, v in g.items():
        mem[GP + o] = v
    f = [random.randrange(256) for _ in range(12)]
    f[2] = random.choice([8, 8, 9, 5])
    for i, b in enumerate(f):
        mem[MSG + i] = b
    A = {"sum": random.randrange(256), "d052": random.choice([1, 1, 0, 2])}
    entry = random.choice(ENTRIES)
    seen.add(entry)
    a0 = random.choice([0, 0, 1, 1, 2, 3, 4, 100, 150, 255, 300])
    a1 = random.choice([0, 1])
    exp = []
    ret = None
    regs = {"a0": a0, "a1": a1, "sp": 0x30000000, "gp": GP, "ra": DONE}
    if entry == 0xf860:
        regs["a0"] = MSG
        b = (f[3] >> 5) & 1
        if g[276] != b:
            g[276] = g[277] = b
            exp += [("changed", 0), ("c4e",)]
        ch = False
        if g[276] != g[277]: f[3] = bit(f[3], 5, g[277]); ch = True
        if c[0] & 0xe0: f[5] = (f[5] & 0xe0) | T1[c[0] >> 5]; ch = True
        if g[278]: f[6] |= 2; ch = True
        elif g[279]: f[6] |= 1; ch = True
        sel = g[280]
        if not sel and (c[1] & 0x60): sel = (c[1] >> 5) & 3
        if g[280] or (c[1] & 0x60):
            v = [0, 0x80, 0x40, 0][sel]
            if v != (f[6] & 0xc0): f[6] = (f[6] & 0x3f) | v; ch = True
        if ch:
            f[9] = (f[9] + 16) & 255
            exp.append(("sum", MSG, 7, tuple(f)))
            f[2 + f[2]] = A["sum"]
            exp.append(("send", MSG, tuple(f)))
            sent += 1
    elif entry == 0xfa7c:
        regs["a0"] = MSG
        ch = False
        if g[284] == 1: f[4] = (f[4] & ~0xe & 255) | 2; ch = True
        elif g[284] == 2: f[4] = (f[4] & ~0xe & 255) | 6; ch = True
        b = f[4] & 1
        if g[285] != b: g[285] = g[286] = b
        if g[286] != g[285]: f[4] = bit(f[4], 0, g[286]); ch = True
        if ch:
            exp.append(("send", MSG, tuple(f)))
            sent += 1
    elif entry == 0xfa62:
        regs["a0"] = MSG
        v = (f[4] >> 1) & 7
        if g[281] != v:
            g[281] = v
            exp.append(("fd6a", 0))
    elif entry == 0xf97c:
        g[277] = a0 & 255
        exp += [("report", a0), ("changed", 0)]
    elif entry == 0xf998:
        if a0 <= 3: g[280] = a0
    elif entry in (0xf9a4, 0xfa24, 0xfa30):
        which = {0xf9a4: a1, 0xfa24: 1, 0xfa30: 0}[entry]
        exp.append(("d052",))
        if A["d052"] == 1:
            if which:
                g[278] = a0 & 255
                if a0: g[279] = 0
            else:
                g[279] = a0 & 255
                if a0: g[278] = 0
            exp.append(("report", a0))
        else:
            exp.append(("p0", 0))
        exp.append(("changed", 0))
    elif entry == 0xf9ec:
        k = c[0] & 7
        if k:
            on = int(a0 >= T2[k])
            if g[277] != on:
                g[277] = on
                exp.append(("changed", 0))
    elif entry == 0xfa3c: g[277] = g[276]
    elif entry == 0xfa4a: g[278] = g[279] = 0
    elif entry == 0xfa50: exp.append(("fill", GP + 276, 0, 5))
    elif entry == 0xfae6:
        g[286] = a0 & 255
        exp.append(("report", a0 ^ 1))
    elif entry == 0xfaf8: g[284] = a0 & 255
    elif entry == 0xfafe: g[286] = g[285]
    elif entry == 0xfb0c: exp.append(("fill", GP + 284, 0, 3))
    else: ret = g[GET[entry]]
    evs, r = drive(entry, regs, mem, A)
    assert evs == exp, (hex(entry), evs, exp)
    if ret is not None:
        assert r["a0"] == ret
    assert {o: mem[GP + o] for o in OFF} == g and [mem[MSG + i] for i in range(12)] == f, hex(entry)
    n += 1
assert seen == set(ENTRIES)
res = {"cases": n, "entries_covered": len(seen), "frames_sent": sent, "rom_tables_match_c": True}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
