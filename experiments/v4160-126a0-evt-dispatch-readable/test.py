import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BFDA = 0x2000bfda
PKT = 0x20940000
IMG = (here.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
ROMT = 0x1a58c
CASES = {0x126e8: "case0", 0x12712: "case1", 0x1272a: "case3", 0x1273e: "case4", 0x127ee: "case6"}
STOPS = set(CASES)


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem):
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return "ret"
        if pc in CASES:
            return CASES[pc]
        regs = dict(r, a0=0); pc = r["ra"]


random.seed(90)
n = 0
paths = set()
for _ in range(120000):
    mem = {}
    put(mem, GP + 84, 0, 4)
    for i in range(68):
        mem[ROMT + i] = IMG[ROMT - 0x8000 + i]
    for i in range(12):
        mem[PKT + i] = random.randrange(256)
    p0 = random.choice([1, 2, 3, 4, 5, 6, 7, 0, 100])
    mem[PKT] = p0
    mem[BFDA] = random.randrange(256); mem[BFDA + 1] = random.randrange(256)
    handle = random.randrange(65536)
    sub = (p0 - 1) & 0xff
    outcome = "ret"
    if sub <= 6:
        outcome = {0: "case0", 1: "case1", 3: "case3", 4: "case4", 6: "case6"}.get(sub, "ret")
    paths.add(outcome)
    oc = drive(0x126a0, {"a0": handle, "a1": PKT, "a2": random.randrange(1, 65536), "sp": SP, "gp": GP, "ra": DONE}, mem)
    assert oc == outcome, (p0, oc, outcome)
    assert g(mem, BFDA, 2) == (handle & 0xffff)
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
