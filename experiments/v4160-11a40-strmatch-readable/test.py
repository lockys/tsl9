import random, json, pathlib, sys, re
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; PROV = 0x40000; SP = 0x30000000
BFEC, BFDC = 0x2000bfec, 0x2000bfdc
PKT = 0x20940000; T92 = 0x20911000
VAL838E, MAIN, ALT = 0x838e, 0x11a96, 0x123ca
P60, P380, P108, P104, P300 = 0xe03c, 0xe17c, 0xe16c, 0xe068, 0xe12c
PF = {60: P60, 380: P380, 108: P108, 104: P104, 300: P300}
PADDR = {PROV + k: v for k, v in PF.items()}
STOPS = set(PADDR.values()) | {VAL838E, MAIN, ALT}
TAG = [107, 104, 105, 100]
src = (here / "strmatch.c").read_text()
assert [int(x) for x in re.search(r"SM_ROM_TAG\[4\] = \{([^}]*)\}", src)[1].split(",")] == TAG


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem, p60seq, v838e):
    evs = []
    it = iter(p60seq)
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=3000)
        if pc == DONE:
            return evs, "ret"
        if pc == MAIN: evs.append(("main",)); return evs, "main"
        if pc == ALT: evs.append(("alt",)); return evs, "alt"
        a = [r[x] for x in ("a0", "a1", "a2")]
        ret = 0
        if pc == P60: evs.append(("p60", a[0], a[1], a[2])); ret = next(it)
        elif pc == VAL838E: evs.append(("v838e", a[0], a[1], a[2])); ret = v838e
        elif pc == P380: evs.append(("p380", a[0]))
        elif pc == P108: evs.append(("alloc",)); ret = PKT
        elif pc == P104: evs.append(("free", a[0]))
        elif pc == P300: evs.append(("p300", a[0], a[1]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(80)
n = 0
paths = set()
for _ in range(200000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    put(mem, GP + 92, T92, 4)
    handles = [random.randrange(65535) for _ in range(3)]
    for i in range(3):
        put(mem, BFEC + 12 * i + 2, handles[i], 2)
        for k in range(4, 10):
            mem[BFEC + 12 * i + k] = random.randrange(256)
    idx = random.randrange(3)
    for i in range(129):
        mem[T92 + i] = random.randrange(256)
    for i in range(16):
        mem[PKT + i] = random.randrange(256)
    mem[PKT] = 176
    put(mem, PKT + 2, handles[idx], 2)
    mem[PKT + 4] = random.choice([27, 29])
    mem[PKT + 10] = random.choice([8, 8, random.randrange(256)])
    cur = random.choice([0, 0x20950000])
    put(mem, BFDC, cur, 4)
    p60seq = [random.choice([0, 0, 1]) for _ in range(4)]
    v838e = random.choice([0, 0, 1])
    real_idx = next(i for i in range(3) if handles[i] == handles[idx])
    slot = BFEC + 12 * real_idx
    exp = [("alloc",)]
    outcome = "ret"
    pit = iter(p60seq)
    matched = False
    for j in range(3):
        rec = T92 + 43 * j
        exp.append(("p60", rec + 3, slot + 4, 6))
        if not next(pit):
            continue
        matched = True
        a0 = (g(mem, PKT + 8, 2) + 1) & 0xffff
        exp.append(("v838e", a0, g(mem, PKT + 12, 4), mem[PKT + 10]))
        if v838e != 0:
            outcome = "ret"
            break
        exp.append(("p60", 0x1a5a8, rec + 9, 4))
        if next(pit) == 0:
            exp.append(("main",)); outcome = "main"
        elif mem[PKT + 10] == 8:
            exp.append(("alt",)); outcome = "alt"
        else:
            outcome = "ret"
        break
    if not matched:
        if not cur:
            exp.append(("p380", g(mem, PKT + 2, 2)))
    if outcome == "ret":
        exp.append(("p300", PKT + 8, mem[PKT + 4]))
        exp.append(("free", PKT))
    paths.add(outcome + ("_match" if matched else "_nomatch"))
    evs, oc = drive(0x119c8, {"a0": 0, "a1": 0x8000, "sp": SP, "gp": GP, "ra": DONE}, mem, p60seq, v838e)
    assert oc == outcome, (outcome, oc, evs)
    assert evs == exp, (evs, exp)
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
