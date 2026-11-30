import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; CFG = 0x20500000; MSG = 0x20700000; FILL = 0x4c000
A9DE, TMR, CAN, F8202, SUM, SEND, FGET, D052, F10402, F828C, NOW, F81EE, APPLY = (
    0xa9de, 0x9124, 0x90b0, 0x8202, 0xed00, 0x12a08, 0x82a8, 0xd052, 0x10402, 0x828c, 0x81b0, 0x81ee, 0xfba2)
BASE = {A9DE, TMR, CAN, F8202, SUM, SEND, FGET, D052, F10402, F828C, NOW, F81EE, FILL}
NAME = {A9DE: "a9de", F8202: "8202", D052: "d052", F10402: "10402", F828C: "828c", NOW: "now", F81EE: "81ee"}


def g4(m, a):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(4))


def drive(pc, regs, mem, stops, A):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *stops}, limit=3000)
        if pc == DONE:
            return evs, r
        a = [r[x] for x in ("a0", "a1", "a2", "a3")]
        ret = 0x6666
        if pc in NAME:
            evs.append((NAME[pc],))
            ret = A[NAME[pc]]
        elif pc == TMR: evs.append(("timer", *a))
        elif pc == CAN: evs.append(("cancel", a[0]))
        elif pc == SUM:
            evs.append(("sum", a[1], tuple(mem.get(a[0] + i, 0) for i in range(12))))
            ret = A["sum"]
        elif pc == SEND: evs.append(("send", tuple(mem.get(a[0] + i, 0) for i in range(12))))
        elif pc == FGET:
            evs.append(("get", a[0], a[1]))
            for i, b in enumerate(A["frame"]):
                mem[a[2] + i] = b
        elif pc == APPLY: evs.append(("apply", tuple(mem.get(a[0] + i, 0) for i in range(12))))
        else: evs.append(("fill", a[0], a[1], a[2]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


ENTRIES = [0xfb1e, 0xfb5e, 0xfd3e, 0xfd5e, 0xfd64, 0xfd6a, 0xfd6a, 0xfda0, 0xfda6, 0xfda6, 0xfdf6, 0xfe08, 0xfe1c,
           0xff44] + [0xfba2] * 10 + [0xfe6a] * 6
random.seed(63)
n = 0
seen = set()
sent = 0
for _ in range(200000):
    mem = {0x40048: FILL & 255, 0x40049: (FILL >> 8) & 255, 0x4004a: 4, 0x4004b: 0}
    for j in range(4):
        mem[GP + 84 + j] = (CFG >> (8 * j)) & 255
    c = [random.choice([0, 0, random.randrange(256)]) for _ in range(12)]
    c[7] = random.choice([0x20, 0x20, 0x30, 0, random.randrange(256)])
    c[9] = random.choice([0, 4, 8, 12, random.randrange(256)])
    for i, b in enumerate(c):
        mem[CFG + i] = b
    s = {288: random.choice([0, 0, 1, 2, 3, 4]), 289: random.choice([0, 0, 1, 2, 3]), 290: random.choice([0, 1, 2, 5]),
         291: random.choice([0, 1]), 292: random.choice([0, 0, 1, 2, 3])}
    for o, v in s.items():
        mem[GP + o] = v
    since = random.choice([0, 5000, 0xfffffff0])
    for j in range(4):
        mem[GP + 296 + j] = (since >> (8 * j)) & 255
    k357 = random.choice([0, 1, 2, 3, 7])
    mem[GP + 357] = k357
    c1d8 = random.choice([0, 2, 0xff])
    c257 = random.choice([0, 1, 2, 0xfd])
    mem[0x2000c1d8], mem[0x2000c257] = c1d8, c257
    f = [random.randrange(256) for _ in range(12)]
    f[2] = random.choice([8, 8, 9, 5])
    f[3] = random.choice([f[3], f[3] & 0xfc, (f[3] & 0xfc) | 1])
    for i, b in enumerate(f):
        mem[MSG + i] = b
    fr = [random.randrange(256) for _ in range(12)]
    fr[2] = random.choice([0, 8, 8])
    A = {"a9de": random.choice([0, 1, 7, 7, 3]), "8202": random.choice([0, 1]), "d052": random.choice([4, 4, 2]),
         "10402": random.choice([0, 8, 9, 100]), "828c": random.choice([1, 1, 0]), "81ee": random.choice([0, 0, 1]),
         "now": (since + random.choice([0, 1499, 1500, 99999])) & M, "sum": random.randrange(256), "frame": fr}
    entry = random.choice(ENTRIES)
    seen.add(entry)
    a0 = random.choice([0, 0, 1, 1, 2, 3])
    exp = []
    ret = None
    stops = set(BASE)
    regs = {"a0": a0, "sp": 0x30000000, "gp": GP, "ra": DONE}

    def refresh():
        exp.append(("get", 1, 13))
        if fr[2]:
            exp.append(("apply", tuple(fr)))

    if entry == 0xfb1e:
        exp.append(("a9de",))
        if A["a9de"] in (1, 7):
            exp.append(("cancel", 0xfb5e))
        else:
            s[288] = 1
            exp.append(("timer", 0xfb1e, 0, 1500, 0))
    elif entry == 0xfb5e:
        exp.append(("a9de",))
        if A["a9de"] == 7:
            s[288] = 2; s[291] = 0
            exp.append(("timer", 0xfb5e, 0, 1500, 0))
        else:
            s[288] = 0
            exp.append(("cancel", 0xfb1e))
    elif entry == 0xfba2:
        regs["a0"] = MSG
        ch = False
        if s[290] == 1:
            if (f[3] & 3) != 1: f[3] = (f[3] & 0xfc) | 1; ch = True
        elif s[290] == 2:
            if f[3] & 3:
                exp.append(("8202",))
                if not A["8202"]: f[3] &= 0xfc; ch = True
        if (c[7] & 0x30) == 0x20 and ((k357 - 1) & 255) > 1:
            if c1d8 & 2: f[4] = (f[4] & 0xe7) | 0x10
            f[6] &= 0xfe; ch = True
        if c[1] & 0x80: f[3] &= 15; ch = True
        if s[288] == 1: f[3] = (f[3] & 0xf3) | 4; ch = True
        elif s[288] == 2:
            f[3] = (f[3] & 0xf3) | 4; s[288] = 3; ch = True
            exp.append(("timer", 0xfd3e, 0, 20, 0))
        elif s[288] == 3:
            s[288] = 0; f[3] &= 0xf3; f[9] = (f[9] + 16) & 255; ch = True
        if s[289] == 1: f[5] |= 0x40; ch = True
        elif s[289] == 2:
            s[289] = 0; f[5] &= 0xbf; f[9] = (f[9] + 16) & 255; ch = True
        if ch:
            f[9] = (f[9] + 16) & 255
            exp.append(("sum", 7, tuple(f)))
            f[2 + f[2]] = A["sum"]
            exp.append(("send", tuple(f)))
            sent += 1
    elif entry == 0xfd3e:
        stops.add(APPLY)
        refresh()
    elif entry == 0xfd5e: s[288] = a0
    elif entry == 0xfd64: ret = s[288]
    elif entry == 0xfda0: ret = s[289]
    elif entry == 0xfd6a:
        if a0 != 3: s[290] = a0
        elif s[290]: s[290] = 2 if s[290] == 1 else 1
        else: s[290] = 2 if (c257 & 3) == 1 else 1
    elif entry == 0xfda6:
        stops.add(APPLY)
        if a0:
            exp.append(("d052",))
            if A["d052"] == 4:
                exp.append(("10402",))
                if A["10402"] > 8:
                    s[289] = 1
                    refresh()
        elif s[289] == 1:
            s[289] = 2
            refresh()
        else:
            s[289] = 0
    elif entry == 0xfdf6:
        s[288] = 1 if a0 else 2
        if not a0: s[291] = 0
    elif entry == 0xfe08:
        exp.append(("a9de",))
        if A["a9de"] == 0: s[288] = 1
        else: s[288] = 2; s[291] = 0
    elif entry == 0xfe1c:
        if a0:
            s[291] = 1
            exp += [("cancel", 0xfb5e), ("timer", 0xfb1e, 0, 500, 0)]
        else:
            exp += [("cancel", 0xfb1e), ("timer", 0xfb5e, 0, 500, 0)]
    elif entry == 0xfe6a:
        if c[9] & 12:
            exp.append(("828c",))
            if A["828c"]:
                if not a0:
                    if s[292]:
                        if s[292] == 2:
                            exp += [("cancel", 0xfb1e), ("cancel", 0xfb5e)]
                            s[288] = 1
                        s[292] = 0
                else:
                    exp.append(("a9de",))
                    if A["a9de"] in (1, 7):
                        if not s[292]:
                            exp.append(("now",))
                            since = A["now"]
                            s[292] = 1 if s[291] else (c[9] >> 2) & 3
                            exp += [("cancel", 0xfb1e), ("cancel", 0xfb5e)]
                            s[288] = 2; s[291] = 0
                    elif s[292] and not s[288]:
                        exp.append(("81ee",))
                        if not A["81ee"]:
                            exp.append(("now",))
                            if ((A["now"] - since) & M) > 1499:
                                s[292] = 0
    else:
        exp.append(("fill", GP + 288, 0, 4))
    evs, r = drive(entry, regs, mem, stops, A)
    assert evs == exp, (hex(entry), evs, exp)
    if ret is not None:
        assert r["a0"] == ret
    assert {o: mem[GP + o] for o in s} == s and g4(mem, GP + 296) == since, (hex(entry), s)
    assert [mem[MSG + i] for i in range(12)] == f, hex(entry)
    n += 1
assert seen == set(ENTRIES)
res = {"cases": n, "entries_covered": len(seen), "frames_sent": sent}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
