import random, json, pathlib, sys, re
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; CFG = 0x20500000; MSG = 0x20700000; CNT = 0x20600000; FILL = 0x4c000
IMG = (here.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
ROM = {a: IMG[a - 0x8000] for a in range(0x1a4e4, 0x1a4e4 + 50)}
TA = list(IMG[0x1a4e4 - 0x8000:0x1a4f4 - 0x8000])
ROWS = [list(IMG[0x1a4f4 - 0x8000 + 17 * i:0x1a4f4 - 0x8000 + 17 * i + 17]) for i in range(2)]
src = (here / "mode_frames.c").read_text()
nums = lambda s: [int(x) for x in re.findall(r"\d+", s)]
assert nums(re.search(r"MO_TAIL_A\[16\] = \{([^}]*)\}", src)[1]) == TA
assert nums(re.search(r"MO_GEN_ROWS\[2\]\[17\] = \{(.*?)\};", src, re.S)[1]) == ROWS[0] + ROWS[1]

TMR, CAN, SUM, SEND, TRACK, F828C, D272, B0FC, F820C, F12B24, CHG, F9AF0, MODE = (
    0x9124, 0x90b0, 0xed00, 0x12a08, 0xebac, 0x828c, 0xd272, 0xb0fc, 0x820c, 0x12b24, 0x13d48, 0x9af0, 0x1074c)
BASE = {TMR, CAN, SUM, SEND, TRACK, F828C, D272, B0FC, F820C, F12B24, CHG, F9AF0, FILL}
BFB4, BFB5, BFB8, BFBC = 0x2000bfb4, 0x2000bfb5, 0x2000bfb8, 0x2000bfbc
PRED = {0x1056e: lambda f: int(f[3] in (9, 10) and not any(f[4:9])), 0x1059c: lambda f: int(not any(f[3:11])),
        0x105c4: lambda f: int(f[3] == 4), 0x105d0: lambda f: int(not any(f[7:11])),
        0x105ec: lambda f: int(f[4] <= 14 and f[5] in (16, 48, 32, 244))}


def drive(pc, regs, mem, stops, A):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *stops}, limit=3000)
        if pc == DONE:
            return evs, r
        a = [r[x] for x in ("a0", "a1", "a2", "a3")]
        ret = 0x6666
        if pc == TMR: evs.append(("timer", *a))
        elif pc == CAN: evs.append(("cancel", a[0]))
        elif pc == SUM:
            evs.append(("sum", a[0], a[1]))
            ret = A["sum"]
        elif pc == SEND: evs.append(("send", tuple(mem.get(a[0] + i, 0) for i in range(12))))
        elif pc == TRACK: evs.append(("track", a[0], a[1], a[2]))
        elif pc == F828C:
            evs.append(("828c",))
            ret = A["828c"]
        elif pc == FILL: evs.append(("fill", a[0], a[1], a[2]))
        elif pc == MODE: evs.append(("mode", a[0]))
        elif pc in (D272, B0FC, F9AF0): evs.append((pc,))
        else: evs.append((pc, a[0]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


ENTRIES = (list(PRED) * 2 + [0x1061c, 0x10630, 0x10630, 0x1069e, 0x106c0, 0x106e0, 0x106e8, 0x1070a, 0x1074c, 0x1074c,
                             0x107c0, 0x10816, 0x10936] + [0x107c6] * 4 + [0x1083c] * 2 + [0x10870] * 3 + [0x108d8] * 4 + [0x10944] * 4)
random.seed(66)
n = 0
seen = set()
sent = 0
for _ in range(200000):
    mem = dict(ROM)
    mem.update({0x40048: FILL & 255, 0x40049: (FILL >> 8) & 255, 0x4004a: 4, 0x4004b: 0})
    for j in range(4):
        mem[GP + 84 + j] = (CFG >> (8 * j)) & 255
    c8 = random.choice([0, 0x80, 0x7f, 0xff])
    mem[CFG + 8] = c8
    st = {BFB4: random.randrange(256), BFB5: random.randrange(8), BFB8: random.choice([0, 1, 1]), GP + 328: random.randrange(16),
          CNT: random.choice([0, 1, 2, 3, 255])}
    for a, v in st.items():
        mem[a] = v
    f = [random.choice([0, 0, 0, random.randrange(256)]) for _ in range(12)]
    f[3] = random.choice([0, 4, 9, 10, 0x10, 0x04, 0x40, 0x01, f[3]])
    f[4] = random.choice([f[4], 14, 15, 1, 0])
    f[5] = random.choice([f[5], 16, 48, 32, 244])
    if random.random() < 0.3:
        f[4:11] = [0] * 7
    for i, x in enumerate(f):
        mem[MSG + i] = x
    A = {"sum": random.choice([f[10], random.randrange(256)]), "828c": random.choice([0, 1])}
    entry = random.choice(ENTRIES)
    seen.add(entry)
    a0 = random.choice([0, 1, 2, 6, 6, 82, 85, 0x106])
    exp = []
    ret = None
    stops = set(BASE)
    regs = {"a0": MSG, "sp": 0x30000000, "gp": GP, "ra": DONE}

    def keepalive(p):
        r_ = PRED[p](f)
        if r_:
            exp.extend([(F820C, 0), ("timer", 0x107c0, 0, 2000, 0)])
        return r_

    def feed(i):
        if not (c8 & 0x80):
            exp.append(("track", i, 82, BFBC))

    if entry in PRED: ret = PRED[entry](f)
    elif entry == 0x1061c:
        st[BFB8] = 0
        exp.append(("cancel", 0x1061c))
    elif entry == 0x10630:
        row = ROWS[int(st[BFB8] != 0)]
        k = st[GP + 328]
        exp.append(("send", (0x1c, 0x02, 8, row[0], 0, 0, 0, 0, 0, (k << 4) & 255, row[1 + k], 0)))
        st[GP + 328] = (k + 1) & 15
    elif entry == 0x1069e:
        exp.append(("sum", MSG, 7))
        ret = int(f[10] == A["sum"])
    elif entry == 0x106c0:
        regs["a0"] = a0
        feed(a0)
    elif entry == 0x106e0: feed(82)
    elif entry == 0x106e8:
        exp.append(("828c",))
        if not A["828c"]: st[BFB4] = (st[BFB4] + 1) & 255
    elif entry == 0x1070a:
        st[BFB8] = 0
        exp += [("fill", GP + 300, 0, 3), ("cancel", 0x1061c), ("fill", BFB8, 0, 12), (F9AF0,), ("cancel", 0x9b36), ("cancel", 0x107c0)]
    elif entry in (0x1074c, 0x107c0):
        m = a0 if entry == 0x1074c else 0
        regs["a0"] = a0
        exp += [(D272,), (B0FC,), (F820C, 0), ("fill", GP + 300, 0, 3)]
        st[BFB4] = 0; st[BFB5] = m & 255
        exp.append((F12B24, m & 255))
        if m: exp.append(("timer", 0x9b36, 1, 500, 0))
        exp.append((CHG, 0))
        if m == 6: exp.append(("timer", 0x10630, 1, 20, 0))
    elif entry == 0x10816:
        regs["a0"] = a0
        st[BFB8] = 1
        exp.append(("timer", 0x1061c, 0, (a0 or 1) * 1000, 0))
    elif entry == 0x107c6:
        stops.add(MODE)
        p = random.choice(list(PRED))
        lim = random.choice([1, 2, 3, 4])
        regs.update(a0=CNT, a1=lim, a2=a0, a3=p, a4=MSG)
        if PRED[p](f):
            cc = (st[CNT] + 1) & 255
            if cc < lim: st[CNT] = cc
            else:
                st[CNT] = 0
                exp += [(F820C, 0), ("mode", a0)]
        else:
            st[CNT] = 0
    elif entry == 0x1083c:
        p = random.choice(list(PRED))
        regs.update(a0=p, a1=MSG)
        ret = keepalive(p)
    elif entry == 0x10936: ret = keepalive(0x1059c)
    elif entry == 0x10870:
        i = 83 if f[3] & 16 else 84 if f[3] & 4 else 85 if f[3] & 64 else 86 if f[3] & 1 else 87 if f[4] & 1 else 82
        if i != 82: exp.append(("timer", 0x106e0, 0, 600, 0))
        feed(i)
    elif entry == 0x108d8:
        if keepalive(0x1056e) and st[BFB8]:
            f[3] = 10; f[9] = (f[9] + 16) & 255; f[10] = TA[f[9] >> 4]
            exp.append(("send", tuple(f))); sent += 1
    else:
        if keepalive(0x105c4) and st[BFB8]:
            a = ((f[4] << 8 | f[5]) + 200) & 0xffff
            b = ((f[6] << 8 | f[7]) + 200) & 0xffff
            f[4], f[5], f[6], f[7] = a >> 8, a & 255, b >> 8, b & 255
            f[8] = (f[8] + 25) & 255
            exp.append(("send", tuple(f))); sent += 1
    evs, r = drive(entry, regs, mem, stops, A)
    assert evs == exp, (hex(entry), evs, exp)
    if ret is not None:
        assert r["a0"] == ret, (hex(entry), r["a0"], ret)
    assert {a: mem[a] for a in st} == st and [mem[MSG + i] for i in range(12)] == f, hex(entry)
    n += 1
assert seen == set(ENTRIES)
res = {"cases": n, "entries_covered": len(seen), "adjusted_frames_sent": sent, "rom_tables_match_c": True}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
