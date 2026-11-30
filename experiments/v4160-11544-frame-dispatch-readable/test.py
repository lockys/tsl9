import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; PROV = 0x40000; SP = 0x30000000
BFE1, BFD4 = 0x2000bfe1, 0x2000bfd4
F = 0x20920000
IMG = (here.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
ROMT = 0x1a548
SCAN, REG, ADV, CASE5, CASE6 = 0x10dcc, 0x11266, 0x11570, 0x1184c, 0x11948
P80, P88 = 0xe050, 0xe058
PADDR = {PROV + 80: P80, PROV + 88: P88}
STOPS = set(PADDR.values()) | {SCAN, REG, ADV, CASE5, CASE6}


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2")]
        if pc == SCAN: evs.append(("scan",))
        elif pc == REG: evs.append(("register", a[0], a[1]))
        elif pc == ADV: evs.append(("adv",))
        elif pc == CASE5: evs.append(("case5",))
        elif pc == CASE6: evs.append(("case6",))
        elif pc == P80: evs.append(("p80", a[0], a[1]))
        else: evs.append(("p88", a[0], a[1], a[2]))
        regs = dict(r, a0=0)
        pc = r["ra"]


random.seed(75)
n = 0
types_seen = set()
for _ in range(120000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    # load ROM jump table (17 entries) so the real dispatch runs
    for i in range(68):
        mem[ROMT + i] = IMG[ROMT - 0x8000 + i]
    flag = random.choice([0, 1])
    mem[BFE1] = flag
    mem[BFD4] = random.randrange(256)
    for i in range(12):
        mem[F + i] = random.randrange(256)
    t = random.choice(list(range(18)) + [0, 1, 13, 16, 5, 6])
    mem[F + 2] = t
    types_seen.add(t)
    exp = []
    if t <= 16:
        if t == 0:
            exp.append(("scan",))
        elif t == 1:
            if flag:
                exp.append(("p80", mem[BFD4], 8))
                exp.append(("p88", mem[BFD4], 16, 0xc80))
            else:
                exp.append(("scan",))
        elif t == 5:
            exp.append(("case5",))
        elif t == 6:
            exp.append(("case6",))
        elif t == 13:
            exp.append(("adv",))
        elif t == 16:
            exp.append(("register", mem[F + 4], F + 5))
    evs = drive(0x11544, {"a0": F, "sp": SP, "gp": GP, "ra": DONE}, mem)
    assert evs == exp, (t, flag, evs, exp)
    n += 1
res = {"cases": n, "types_covered": len(types_seen)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
