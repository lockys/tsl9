import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
BFD8 = 0x2000bfd8
PKT = 0x20940000; T92 = 0x20911000
IMG = (here.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
ROMT = 0x1a58c
CLEAN, UPDATE = 0x10d60, 0x12828
P60 = 0xe03c
PADDR = {PROV + 60: P60}
STOPS = set(PADDR.values()) | {CLEAN, UPDATE}


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem, p60seq):
    evs = []
    it = iter(p60seq)
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return evs, "ret"
        if pc == UPDATE:
            evs.append("update"); return evs, "update"
        a = [r[x] for x in ("a0", "a1", "a2")]
        ret = 0
        if pc == CLEAN: evs.append("cleanup")
        elif pc == P60: evs.append(("p60", a[0], a[1], a[2])); ret = next(it)
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(94)
n = 0
paths = set()
for _ in range(150000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    put(mem, GP + 92, T92, 4)
    for i in range(68):
        mem[ROMT + i] = IMG[ROMT - 0x8000 + i]
    for i in range(16):
        mem[PKT + i] = random.randrange(256)
    mem[PKT] = 7                  # sub-type 6
    for i in range(129):
        mem[T92 + i] = random.randrange(256)
    mem[BFD8] = random.randrange(256)
    val = random.choice([8, 8, random.randrange(1, 65536)])
    p60seq = [random.choice([0, 0, 1]) for _ in range(3)]
    s1 = (val - 1) & 0xff
    exp = ["cleanup"]
    outcome = "ret"
    if s1 == 7:
        it = iter(p60seq)
        for j in range(3):
            exp.append(("p60", T92 + 43 * j + 3, PKT + 2, 6))
            if next(it):
                paths.add("update"); outcome = "update"; exp.append("update")
                break
        else:
            paths.add("nomatch")
    else:
        paths.add("skip")
    evs, oc = drive(0x126a0, {"a0": random.randrange(65536), "a1": PKT, "a2": val, "sp": SP, "gp": GP, "ra": DONE}, mem, p60seq)
    assert oc == outcome and evs == exp, (val, s1, oc, outcome, evs, exp)
    assert mem[BFD8] == 0
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
