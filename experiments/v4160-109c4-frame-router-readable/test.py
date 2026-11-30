import random, json, pathlib, sys, re
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; MSG = 0x20700000; FILL = 0x4c000
BFB4, BFB8, BFC4 = 0x2000bfb4, 0x2000bfb8, 0x2000bfc4
IMG = (here.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
ROM = {a: IMG[a - 0x8000] for a in range(0x1a518, 0x1a518 + 48)}
TA = [list(IMG[o - 0x8000:o - 0x8000 + 16]) for o in (0x1a518, 0x1a528, 0x1a538)]
src = (here / "frame_router.c").read_text()
nums = lambda s: [int(x) for x in re.findall(r"\d+", s)]
for name, t in (("FR_TAB_A", TA[0]), ("FR_TAB_B", TA[1]), ("FR_TAB_C", TA[2])):
    assert nums(re.search(r"const uint8_t " + name + r"\[16\] = \{([^}]*)\}", src)[1]) == t

KA, SEND, FEED, VOTE, FILLc = 0x1083c, 0x12a08, 0x106c0, 0x107c6, FILL
STOPS = {KA, SEND, FEED, VOTE, FILLc}
VOTEOFF = [322, 323, 324, 325, 326, 327]


def drive(pc, regs, mem, A):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=3000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2", "a3", "a4")]
        ret = 0x6666
        if pc == KA:
            evs.append(("ka", a[0]))
            ret = A["ka"]
        elif pc == SEND: evs.append(("send", tuple(mem.get(a[0] + i, 0) for i in range(12))))
        elif pc == FEED: evs.append(("feed", a[0]))
        elif pc == VOTE: evs.append(("vote", a[0], a[1], a[2], a[3]))
        else: evs.append(("fill", a[0], a[1], a[2]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


ENTRIES = [0x109c4, 0x10a00, 0x10a16, 0x10a16, 0x10ac6, 0x10ac6, 0x10b0a, 0x10b0a, 0x10c1e] + [0x10b60] * 7
random.seed(67)
n = 0
seen = set()
sent = 0
for _ in range(200000):
    mem = dict(ROM)
    mem.update({0x40048: FILL & 255, 0x40049: (FILL >> 8) & 255, 0x4004a: 4, 0x4004b: 0})
    tf = random.choice([0, 1, 1])
    sel = random.choice([0, 0, 1, 7])
    mem[BFB8], mem[BFC4] = tf, sel
    votes = {o: random.randrange(256) for o in VOTEOFF}
    for o, v in votes.items():
        mem[GP + o] = v
    f = [random.randrange(256) for _ in range(12)]
    entry = random.choice(ENTRIES)
    if entry == 0x10b60:
        f[0], f[1] = (lambda t: (t & 255, t >> 8))(random.choice([820, 1001, 1176, 393, 929, 540, 100, 2000]))
    for i, b in enumerate(f):
        mem[MSG + i] = b
    A = {"ka": random.choice([0, 1, 1])}
    seen.add(entry)
    exp = []
    if entry == 0x109c4:
        exp.append(("ka", 0x105d0))
        if A["ka"] and tf:
            f[3] = 2
            exp.append(("send", tuple(f))); sent += 1
    elif entry == 0x10a00:
        if tf:
            f[6] = 8
            exp.append(("send", tuple(f))); sent += 1
    elif entry == 0x10a16:
        exp.append(("ka", 0x105ec))
        if A["ka"] and tf:
            idx = (f[4] + 1) % 15
            f[5] = 48; f[4] = idx
            if sel:
                f[3] = TA[0][idx]; f[6] = 0x2b; f[7] = 0x2e; f[8] = f[9] = f[10] = 0
            elif not (f[6] | f[7] << 8):
                f[3] = TA[1][idx]
            else:
                f[3] = TA[2][idx]; f[6] = 0x5d; f[7] = 0x59; f[8] = f[9] = f[10] = 0
            exp.append(("send", tuple(f))); sent += 1
    elif entry == 0x10ac6:
        i = 83 if f[3] & 0x40 else 84 if f[4] & 0x20 else 85 if f[3] & 0x80 else 86 if f[4] & 0x10 else 87 if f[3] & 0x10 else 82
        exp.append(("feed", i))
    elif entry == 0x10b0a:
        sel = 1
        i = (87 if f[4] & 0x40 else 86 if f[5] & 1 else 84 if f[5] & 2 else 82 if not (f[5] & 4)
             else 83 if f[4] & 0x10 else 82 if not (f[4] & 0x20) else 85)
        exp.append(("feed", i))
    elif entry == 0x10c1e:
        exp.append(("fill", BFB4, 0, 20))
    else:
        t = f[0] | f[1] << 8
        tbl = {820: (322, 3, 1, 0x1069e), 1001: (322, 3, 1, 0x1069e), 1176: (323, 4, 6, 0x1059c),
               393: (324, 10, 4, 0x105d0), 929: (325, 10, 5, 0x105ec)}
        if t in tbl:
            o, lim, mode, p = tbl[t]
            exp.append(("vote", GP + o, lim, mode, p))
        elif t == 540:
            exp.append(("vote", GP + 326, 10, 2, 0x1056e))
            exp.append(("vote", GP + 327, 10, 3, 0x105c4))
    evs = drive(entry, {"a0": MSG, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem, A)
    assert evs == exp, (hex(entry), evs, exp)
    assert mem[BFC4] == sel and [mem[MSG + i] for i in range(12)] == f, hex(entry)
    assert {o: mem[GP + o] for o in VOTEOFF} == votes, hex(entry)
    n += 1
assert seen == set(ENTRIES)
res = {"cases": n, "entries_covered": len(seen), "adjusted_frames_sent": sent, "rom_tables_match_c": True}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
