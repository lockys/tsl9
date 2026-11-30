import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BFDA, BFD8, BFE0 = 0x2000bfda, 0x2000bfd8, 0x2000bfe0
PKT = 0x20940000
IMG = (here.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
ROMT = 0x1a58c
CLEAN, SCAN, WRAP, AGG = 0x10d60, 0x10dcc, 0x11252, 0x110f8
STOPS = {CLEAN, SCAN, WRAP, AGG}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return evs
        evs.append({CLEAN: "cleanup", SCAN: "scan", WRAP: "wrap", AGG: "agg"}[pc])
        regs = dict(r, a0=0); pc = r["ra"]


random.seed(91)
n = 0
paths = set()
for _ in range(120000):
    mem = {}
    put(mem, GP + 84, 0, 4)
    for i in range(68):
        mem[ROMT + i] = IMG[ROMT - 0x8000 + i]
    for i in range(12):
        mem[PKT + i] = random.randrange(256)
    p0 = random.choice([1, 2, 4])     # sub 0 / 1 / 3
    mem[PKT] = p0
    for a in (BFD8, BFE0):
        mem[a] = random.randrange(256)
    handle = random.randrange(65536)
    exp = []
    w8, w0 = mem[BFD8], mem[BFE0]
    if p0 == 1:
        paths.add("case0"); exp = ["cleanup", "scan"]; w8 = 1; w0 = 1
    elif p0 == 2:
        paths.add("case1"); exp = ["cleanup", "wrap", "agg"]; w8 = 0; w0 = 0
    else:
        paths.add("case3"); exp = ["agg"]
    evs = drive(0x126a0, {"a0": handle, "a1": PKT, "a2": random.randrange(1, 65536), "sp": SP, "gp": GP, "ra": DONE}, mem)
    assert evs == exp, (p0, evs, exp)
    assert g(mem, BFDA, 2) == (handle & 0xffff)
    if p0 in (1, 2):
        assert mem[BFD8] == w8 and mem[BFE0] == w0, (p0, mem[BFD8], mem[BFE0])
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
