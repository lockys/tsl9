import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; CFG = 0x20500000; MSG = 0x20700000
F8202, AC0A, B0B0, D052, EV, GATE, C4E, AB68, F828C, F414, REP = (0x8202, 0xac0a, 0xb0b0, 0xd052, 0x167a6, 0x8248, 0x13c4e,
                                                                 0xab68, 0x828c, 0xf414, 0x1040e)
BASE = {F8202, AC0A, B0B0, D052, EV, GATE, C4E, AB68, F828C, F414}
NAME = {F8202: "8202", D052: "d052", AB68: "ab68", F828C: "828c"}
BYTES = [82, 308, 309, 310, 311, 312, 313, 314, 315, 316, 317]


def drive(pc, regs, mem, stops, A):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *stops}, limit=3000)
        if pc == DONE:
            return evs, r
        a = [r[x] for x in ("a0", "a1", "a2", "a3", "a4")]
        ret = 0x6666
        if pc in NAME:
            evs.append((NAME[pc],))
            ret = A[NAME[pc]]
        elif pc == GATE: evs.append(("gate", *a))
        elif pc == C4E: evs.append(("changed",))
        elif pc == F414: evs.append(("f414",))
        elif pc == EV: evs.append(("event", a[0]))
        elif pc == REP: evs.append(("rep", a[0]))
        else: evs.append((pc, a[0]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


def s16(v):
    v &= 0xffff
    return v - 0x10000 if v & 0x8000 else v


ANG = [0, 60, 61, 200, 201, 249, 250, 450, 451, 900, 901, 3000, 8191]
ENTRIES = [0x10288] * 6 + [0x10440] * 8 + [0x10402, 0x10408, 0x1040e, 0x1040e, 0x10556]
random.seed(65)
n = 0
seen = set()
stages = set()
for _ in range(250000):
    mem = {}
    for j in range(4):
        mem[GP + 84 + j] = (CFG >> (8 * j)) & 255
    c7 = random.choice([0, 4, 0x80, 0x84, random.randrange(256)])
    mem[CFG + 7] = c7
    b = {o: random.choice([0, 0, 1]) for o in BYTES}
    b[317] = random.choice([0, 0, 1, 2, 3])
    for o, v in b.items():
        mem[GP + o] = v
    spd = random.choice([0, 0, 7, 30, 31, 60, 100, 137, 138, 300])
    mem[GP + 80], mem[GP + 81] = spd & 255, spd >> 8
    ang0 = random.randrange(65536)
    mem[GP + 320], mem[GP + 321] = ang0 & 255, ang0 >> 8
    f = [random.randrange(256) for _ in range(12)]
    entry = random.choice(ENTRIES)
    seen.add(entry)
    if entry == 0x10288:
        nv = random.choice([spd, 0, 511, 5, 30, 59, 60, 61, 70, 137, 138, 200, 400, random.randrange(512)])
        f[6] = nv & 255
        f[7] = (f[7] & 0xfe) | (nv >> 8)
    elif entry == 0x10440:
        a = random.choice(ANG) * random.choice([1, -1]) + random.choice([0, 0, 0, 1, -1])
        a = max(-8192, min(8191, a))
        raw = a + 0x2000
        f[5] = raw & 255
        f[6] = (f[6] & 0xc0) | (raw >> 8)
    for i, x in enumerate(f):
        mem[MSG + i] = x
    A = {"8202": random.choice([0, 1]), "d052": random.choice([4, 4, 2]), "ab68": random.choice([0, 5, 9, 10, 12, 20, 60]),
         "828c": random.choice([1, 1, 0])}
    a0 = random.choice([170, 171, 5])
    exp = []
    ret = None
    stops = set(BASE)
    regs = {"a0": MSG, "sp": 0x30000000, "gp": GP, "ra": DONE}
    ang = ang0
    if entry == 0x10288:
        v = ((f[7] & 1) << 8) | f[6]
        if v == 511: v = 0
        if spd != v:
            spd = v
            if c7 & 4:
                if v > 137:
                    if not b[311]:
                        b[311] = 1
                        exp.append(("8202",))
                        if A["8202"]: exp += [(AC0A, 0), (B0B0, 4)]
                else:
                    b[311] = 0
            if v == 0:
                b[309] = 0
                exp.append(("event", 138))
            elif not b[309]:
                b[309] = 1
                exp.append(("d052",))
                if A["d052"] == 4: exp.append(("event", 149))
            for lo, off, code in ((5, 310, 139), (15, 312, 140), (25, 313, 141), (35, 314, 142), (45, 315, 143), (55, 316, 144)):
                exp.append(("gate", v, lo, lo + 5, GP + off, code))
            exp += [("changed",), ("ab68",)]
            lim = (A["ab68"] * 5 + 10) & 255
            if not b[308]:
                if v > lim and lim > 59: b[308] = 1; exp.append(("event", 159))
            elif v <= lim: b[308] = 0; exp.append(("event", 158))
        bit = (f[7] >> 1) & 1
        if b[82] != bit:
            b[82] = bit
            exp.append(("changed",))
    elif entry == 0x10440:
        stops.add(REP)
        a = ((((f[6] & 63) << 8) | f[5]) - 0x2000)
        ang = a & 0xffff
        if (c7 & 0x80) and spd <= 30 and abs(a) > 249: exp.append(("f414",))
        st = b[317]
        done = False
        if abs(a) <= 60:
            if st: b[317] = 0; exp.append(("rep", 170))
            else: done = True
        elif st == 0:
            if a < -200: b[317] = 1; exp.append(("rep", 171))
            elif a > 200: b[317] = 1; exp.append(("rep", 174))
            else: done = True
        elif st == 1:
            if a < -450: b[317] = 2; exp.append(("rep", 172))
            elif a > 450: b[317] = 2; exp.append(("rep", 175))
            else: done = True
        if not done and b[317] == 2:
            if a < -900: b[317] = 3; exp.append(("rep", 173))
            elif a > 900: b[317] = 3; exp.append(("rep", 176))
        stages.add((st, b[317]))
    elif entry == 0x10402: ret = spd
    elif entry == 0x10408: ret = b[82]
    elif entry == 0x1040e:
        regs["a0"] = a0
        exp.append(("828c",))
        if A["828c"]:
            exp.append(("d052",))
            if A["d052"] == 4:
                exp.append(("8202",))
                if not A["8202"]: exp.append(("event", a0))
    else:
        ret = abs(s16(ang0)) & 0xffff
    evs, r = drive(entry, regs, mem, stops, A)
    assert evs == exp, (hex(entry), evs, exp)
    if ret is not None:
        assert r["a0"] == ret, hex(entry)
    assert {o: mem[GP + o] for o in BYTES} == b, (hex(entry), b)
    assert mem[GP + 80] | mem[GP + 81] << 8 == spd and mem[GP + 320] | mem[GP + 321] << 8 == ang, hex(entry)
    n += 1
assert seen == set(ENTRIES)
res = {"cases": n, "entries_covered": len(seen), "angle_stage_transitions": len(stages)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
