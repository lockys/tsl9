import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
BFEC, BFE0, BFD8 = 0x2000bfec, 0x2000bfe0, 0x2000bfd8
PKT = 0x20940000; T92 = 0x20911000
IMG = (here.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
ROMT = 0x1a58c
CLEAN, MISC, SCAN, REQ = 0x10d60, 0x130d6, 0x10dcc, 0x10e82
PF = {60: 0xe03c, 360: 0xe168, 72: 0xe048, 380: 0xe17c}
PADDR = {PROV + k: v for k, v in PF.items()}
STOPS = set(PADDR.values()) | {CLEAN, MISC, SCAN, REQ}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def sr(x):
    return ("pkt", x - PKT) if PKT <= x < PKT + 32 else ("slot", x - BFEC) if BFEC <= x < BFEC + 36 else x


def drive(pc, regs, mem, p60seq):
    evs = []
    it = iter(p60seq)
    rev = {v: off for off, v in PF.items()}
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=3000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2")]
        ret = 0
        if pc in rev:
            off = rev[pc]
            if off == 60: evs.append(("p60", sr(a[0]), sr(a[1]), a[2])); ret = next(it)
            elif off == 360: evs.append(("attr", a[0], a[1], sr(a[2])))
            elif off == 72: evs.append(("fill", a[0], a[1], a[2]))
            elif off == 380: evs.append(("p380", a[0]))
        elif pc == CLEAN: evs.append("cleanup")
        elif pc == MISC: evs.append("misc")
        elif pc == SCAN: evs.append("scan")
        elif pc == REQ: evs.append(("request", a[0])); return evs
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(95)
n = 0
paths = set()
for _ in range(120000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    put(mem, GP + 92, T92, 4)
    for i in range(68):
        mem[ROMT + i] = IMG[ROMT - 0x8000 + i]
    for i in range(16):
        mem[PKT + i] = random.randrange(256)
    mem[PKT] = 7
    for i in range(129):
        mem[T92 + i] = random.randrange(256)
    handles = [random.choice([0xfffe, 0xfffe, random.randrange(65535)]) for _ in range(3)]
    for i in range(3):
        put(mem, BFEC + 12 * i + 2, handles[i], 2)
        for k in range(4, 10):
            mem[BFEC + 12 * i + k] = random.randrange(256)
    mem[BFE0] = random.randrange(256)
    # p60 sequence: [case6 match (1)] + [one per non-free slot]
    slot_p60 = [random.choice([0, 0, 1]) for _ in range(3)]
    p60seq = [1] + slot_p60
    exp = ["cleanup", ("p60", (T92 + 3) if False else ("slot", -0), 0, 0)]  # placeholder, rebuilt below
    exp = ["cleanup", ("p60", T92 + 3, ("pkt", 2), 6), "update_entered"]
    # build expected from match at record 0
    exp = ["cleanup", ("p60", T92 + 3, ("pkt", 2), 6)]
    exp.append(("attr", 1047, 7, ("pkt", 1)))
    exp.append(("fill", T92, 0, 43))
    exp.append("misc")
    it = iter(slot_p60)
    for i in range(3):
        if handles[i] == 0xfffe:
            continue
        exp.append(("p60", ("slot", 12 * i + 4), ("pkt", 2), 6))
        if next(it):
            exp.append(("p380", handles[i]))
    exp.append("scan")
    exp.append(("request", 4))
    paths.add("update")
    evs = drive(0x126a0, {"a0": random.randrange(65536), "a1": PKT, "a2": 8, "sp": SP, "gp": GP, "ra": DONE}, mem, p60seq)
    assert evs == exp, (handles, evs, exp)
    assert mem[BFE0] == 0 and mem[BFD8] == 0
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
