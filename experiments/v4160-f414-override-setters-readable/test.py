import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; S = 0x2000bf90; G = 0x2000c1d0; FILL = 0x4c000; C1C1 = 0x2000c1c1
APPLY, TMR, CAN, FGET, REP, CHG, TA, TB = 0xf1c2, 0x9124, 0x90b0, 0x82a8, 0x9792, 0x13d48, 0xf4d0, 0xf578
BASE = {APPLY, TMR, CAN, FGET, REP, CHG, FILL}
(R6345, R5123, R601, SEEN95, WANT95, SEEN30, STRIP, HOLD3A, R1034, R67, R35, HOLD3B, HOLD5B, SET3A, VAL3A, SET5A,
 VAL5A, PHA, SET3B, VAL3B, SET5B, VAL5B, STEPB, GROUP) = range(24)


def drive(pc, regs, mem, stops, fr):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *stops}, limit=3000)
        if pc == DONE:
            return evs, r
        a = [r[x] for x in ("a0", "a1", "a2", "a3")]
        if pc == APPLY: evs.append(("apply", a[0] if a[0] == G else "stack", tuple(mem.get(a[0] + i, 0) for i in range(12)), a[1]))
        elif pc == TMR: evs.append(("timer", *a))
        elif pc == CAN: evs.append(("cancel", a[0]))
        elif pc == FGET:
            evs.append(("get", a[0], a[1]))
            for i, b in enumerate(fr):
                mem[a[2] + i] = b
        elif pc == REP: evs.append(("report", a[0]))
        elif pc == CHG: evs.append(("changed", a[0]))
        elif pc == FILL: evs.append(("fill", a[0], a[1], a[2]))
        else: evs.append(("tick", pc, a[0]))
        regs = dict(r, a0=0x3333)
        pc = r["ra"]


def bit(b, n, on):
    return (b & ~(1 << n) & 255) | ((on & 1) << n)


GETTERS = {0xf65c: SEEN30, 0xf67e: R1034, 0xf6b0: SET3A, 0xf6e2: SET5A, 0xf714: SET3B, 0xf746: SET5B, 0xf78c: HOLD5B,
           0xf7d2: HOLD3B, 0xf822: GROUP}
SWITCH = {0xf688: (PHA, SET3A, SET5A, TA), 0xf6ba: (PHA, SET5A, SET3A, TA), 0xf6ec: (STEPB, SET3B, SET5B, TB),
          0xf71e: (STEPB, SET5B, SET3B, TB)}
ENTRIES = ([0xf414, 0xf468, 0xf4d0, 0xf578, 0xf630, 0xf63c, 0xf666, 0xf672, 0xf750, 0xf796, 0xf7dc, 0xf7ec, 0xf800,
            0xf80a, 0xf818, 0xf82c, 0xf838, 0xf84a] + list(GETTERS) + list(SWITCH) * 4 + [0xf4d0, 0xf578] * 4)
random.seed(61)
n = 0
seen = set()
for _ in range(150000):
    mem = {0x40048: FILL & 255, 0x40049: (FILL >> 8) & 255, 0x4004a: 4, 0x4004b: 0}
    s = [random.choice([0, 0, 1, 1, 2, 3, 4, 255]) for _ in range(24)]
    for i, b in enumerate(s):
        mem[S + i] = b
    gf = [random.randrange(256) for _ in range(12)]
    for i, b in enumerate(gf):
        mem[G + i] = b
    fr = [random.randrange(256) for _ in range(12)]
    c1 = random.choice([0x20, 0x2f, 0xa5, random.randrange(256)])
    mem[C1C1] = c1
    entry = random.choice(ENTRIES)
    seen.add(entry)
    a0 = random.choice([0, 0, 1, 1, 2, 77])
    a1 = random.choice([0, 1])
    exp = []
    ret = None
    stops = set(BASE)
    ga = ("apply", G, tuple(gf), 1)
    if entry == 0xf414:
        if not s[HOLD3A]:
            s[HOLD3A] = 1
            exp.append(ga)
        exp.append(("timer", 0xf468, 0, 5000, 0))
    elif entry == 0xf468:
        s[HOLD3A] = 0
        exp.append(ga)
    elif entry == 0xf4d0:
        f = list(fr)
        s[PHA] = int(s[PHA] == 0)
        exp += [("get", 1, 2), ("timer", 0xf4d0, 0, 50, 0)]
        if s[SET3A]: f[3] = bit(f[3], 3, s[PHA])
        s[VAL3A] = (f[3] >> 3) & 1
        if s[SET5A]: f[5] = bit(f[5], 7, s[PHA])
        s[VAL5A] = f[5] >> 7
        exp.append(("apply", "stack", tuple(f), 1))
    elif entry == 0xf578:
        f = list(fr)
        on = (~s[STEPB]) & 1
        s[STEPB] = (s[STEPB] + 1) & 255
        exp.append(("get", 1, 2))
        if s[STEPB] > 3:
            s[STEPB] = 0
            exp.append(("timer", 0xf578, 0, 1500, 0))
        else:
            exp.append(("timer", 0xf578, 0, 135, 0))
        if s[SET3B]: f[3] = bit(f[3], 3, on)
        s[VAL3B] = (f[3] >> 3) & 1
        if s[SET5B]: f[5] = bit(f[5], 7, on)
        s[VAL5B] = f[5] >> 7
        exp.append(("apply", "stack", tuple(f), 1))
    elif entry in SWITCH:
        ph, en, other, cb = SWITCH[entry]
        stops |= {TA, TB}
        oth = s[other]
        s[en] = a0
        if a0:
            if not oth:
                s[ph] = 0
                exp.append(("tick", cb, 0))
        else:
            exp.append(ga)
            if not oth:
                exp.append(("cancel", cb))
        if a1:
            exp.append(("report", a0))
        exp.append(("changed", 0))
    elif entry == 0xf630: s[STRIP] = 1
    elif entry == 0xf63c:
        s[STRIP] = 1
        exp.append(("timer", 0xf0c6, 0, 10000, 0))
    elif entry == 0xf666: s[R67] = 1
    elif entry == 0xf672:
        s[R1034] = a0
        exp.append(("report", a0))
    elif entry in (0xf750, 0xf796):
        s[HOLD5B if entry == 0xf750 else HOLD3B] = a0
        exp.append(ga)
        if a1:
            exp.append(("report", a0))
    elif entry == 0xf7dc: s[R601] = int(a0 != 0) + 1
    elif entry == 0xf7ec: ret = int((c1 & 0x70) == 0x20)
    elif entry == 0xf800: s[WANT95] = a0
    elif entry == 0xf80a: ret = int(s[WANT95] != 0)
    elif entry == 0xf818: s[R5123] = a0
    elif entry == 0xf82c: s[R35] = 1
    elif entry == 0xf838: s[WANT95] = s[SEEN95]
    elif entry == 0xf84a: exp.append(("fill", S, 0, 24))
    else: ret = s[GETTERS[entry]]
    evs, r = drive(entry, {"a0": a0, "a1": a1, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem, stops, fr)
    assert evs == exp, (hex(entry), evs, exp)
    if ret is not None:
        assert r["a0"] == ret, hex(entry)
    assert [mem[S + i] for i in range(24)] == s, (hex(entry), s)
    assert [mem[G + i] for i in range(12)] == gf
    n += 1
assert seen == set(ENTRIES)
res = {"cases": n, "entries_covered": len(seen)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
