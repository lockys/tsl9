import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
BFEC, BFDC, BFE0 = 0x2000bfec, 0x2000bfdc, 0x2000bfe0
PKT = 0x20940000; T92 = 0x20911000; REC = 0x20970000
IMG = (here.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
ROMT = 0x1a58c
CLEAN, FREEFN, REQ, SCAN = 0x10d60, 0x10d9a, 0x10e82, 0x10dcc
PF = {64: 0xe040, 360: 0xe168, 112: 0xe070, 72: 0xe048, 76: 0xe04c}
PADDR = {PROV + k: v for k, v in PF.items()}
STOPS = set(PADDR.values()) | {CLEAN, REQ, SCAN}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def sr(x):
    return ("pkt", x - PKT) if PKT <= x < PKT + 32 else ("rec", x - REC) if REC <= x < REC + 48 else x


def drive(pc, regs, mem, alloc_rec):
    evs = []
    rev = {v: off for off, v in PF.items()}
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=3000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2")]
        ret = 0
        if pc in rev:
            off = rev[pc]
            if off == 64: evs.append("p64"); ret = 1
            elif off == 360: evs.append(("attr", a[0], a[1], sr(a[2])))
            elif off == 112: evs.append(("alloc", a[0])); ret = alloc_rec
            elif off == 72: evs.append(("fill", sr(a[0]), a[1], a[2]))
            elif off == 76: evs.append(("copy", sr(a[0]), sr(a[1]), a[2]))
        elif pc == CLEAN: evs.append("cleanup")
        elif pc == REQ: evs.append(("request", a[0]))
        elif pc == SCAN: evs.append("scan"); return evs
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(93)
n = 0
paths = set()
for _ in range(80000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    put(mem, GP + 92, T92, 4)
    for i in range(68):
        mem[ROMT + i] = IMG[ROMT - 0x8000 + i]
    for i in range(32):
        mem[PKT + i] = random.randrange(256)
    mem[PKT] = 5
    for i in range(129):
        mem[T92 + i] = random.randrange(256)
    for i in range(3):
        put(mem, BFEC + 12 * i + 2, 0xfffe, 2)       # all free -> 0x10d9a returns 0 (<=2)
    mem[BFE0] = random.randrange(256)
    for i in range(48):
        mem[REC + i] = random.randrange(256)
    alloc_ok = random.random() < 0.8
    rec = REC if alloc_ok else 0
    exp = ["cleanup", "p64"]
    exp.append(("attr", 1047, 7, ("pkt", 1)))
    exp.append(("alloc", 48))
    w = {}
    if alloc_ok:
        paths.add("ok")
        exp.append(("fill", ("rec", 0), 0, 48))
        w[REC + 32] = 0xfffe
        w[REC + 0] = mem[PKT + 1]
        exp.append(("copy", ("rec", 1), ("pkt", 2), 6))
        exp.append(("copy", ("rec", 7), ("pkt", 8), 24))
        exp.append(("request", 0))
        exp.append("scan")
        w[BFE0] = 1
    else:
        paths.add("noalloc")
    evs = drive(0x126a0, {"a0": random.randrange(65536), "a1": PKT, "a2": 32, "sp": SP, "gp": GP, "ra": DONE}, mem, rec)
    assert evs == exp, (alloc_ok, evs, exp)
    assert g(mem, BFDC, 4) == rec
    if alloc_ok:
        assert g(mem, REC + 32, 2) == 0xfffe and mem[REC] == mem[PKT + 1]
        assert mem[BFE0] == 1
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
