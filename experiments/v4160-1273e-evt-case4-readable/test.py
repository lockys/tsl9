import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BFD8, BFDA, BFEC = 0x2000bfd8, 0x2000bfda, 0x2000bfec
PKT = 0x20940000; T92 = 0x20911000
IMG = (here.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
ROMT = 0x1a58c
CLEAN, FREE, REQ, SETUP = 0x10d60, 0x10d9a, 0x10e82, 0x12782
P64 = 0xe040
PADDR = {0x40000 + 64: P64}
STOPS = set(PADDR.values()) | {CLEAN, REQ, SETUP}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem, p64seq):
    evs = []
    it = iter(p64seq)
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return evs, "ret"
        if pc == SETUP:
            evs.append("setup"); return evs, "setup"
        a = [r[x] for x in ("a0",)]
        ret = 0
        if pc == CLEAN: evs.append("cleanup")
        elif pc == P64: evs.append("p64"); ret = next(it)
        elif pc == REQ:
            evs.append(("request", a[0])); return evs, "ret"
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(92)
n = 0
paths = set()
for _ in range(150000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    put(mem, GP + 92, T92, 4)
    for i in range(68):
        mem[ROMT + i] = IMG[ROMT - 0x8000 + i]
    for i in range(12):
        mem[PKT + i] = random.randrange(256)
    mem[PKT] = 5                  # sub-type 4
    for i in range(129):
        mem[T92 + i] = random.randrange(256)
    handles = [random.choice([0xfffe, random.randrange(65535)]) for _ in range(3)]
    for i in range(3):
        put(mem, BFEC + 12 * i + 2, handles[i], 2)
    mem[BFD8] = random.randrange(256)
    # val: s1 = (val-1)&0xff must be 31 to proceed
    val = random.choice([32, 32, random.randrange(1, 65536)])
    p64seq = [random.choice([0, 0, 1]) for _ in range(3)]
    s1 = (val - 1) & 0xff
    exp = ["cleanup"]
    outcome = "ret"
    if s1 == 31:
        used = None
        it = iter(p64seq)
        for j in range(3):
            exp.append("p64")
            if next(it):
                used = j
                break
        if used is not None:
            free = next((i for i in range(3) if handles[i] == 0xfffe), 3)
            if free > 2:
                paths.add("nofree"); exp.append(("request", 6))
            else:
                paths.add("setup"); outcome = "setup"; exp.append("setup")
        else:
            paths.add("noused"); exp.append(("request", 5))
    else:
        paths.add("skip")
    evs, oc = drive(0x126a0, {"a0": random.randrange(65536), "a1": PKT, "a2": val, "sp": SP, "gp": GP, "ra": DONE}, mem, p64seq)
    assert oc == outcome and evs == exp, (val, s1, oc, outcome, evs, exp)
    assert mem[BFD8] == 0
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
