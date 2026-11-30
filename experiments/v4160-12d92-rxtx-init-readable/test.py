import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
SINK_EN = 0x40006414
FILL, HW, MEMSET, APPLY = 0xe048, 0x9a24, 0x8520, 0x18ab0
PADDR = {PROV + 72: FILL}
STOPS = set(PADDR.values()) | {HW, MEMSET, APPLY}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def sr(x):
    return ("sp", x - SP) if SP - 0x40 <= x <= SP else x


def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2")]
        if pc == FILL: evs.append(("fill", a[0], a[1], a[2]))
        elif pc == HW: evs.append(("hw", a[0], a[1], a[2]))
        elif pc == MEMSET:
            evs.append(("memset", sr(a[0]), a[1], a[2]))
            for j in range(a[2]):
                mem[a[0] + j] = a[1] & 0xff
        elif pc == APPLY: evs.append(("apply", a[0], tuple(mem.get(a[1] + j, 0) for j in range(32))))
        regs = dict(r, a0=0)
        pc = r["ra"]


random.seed(107)
n = 0
divs = set()
for _ in range(60000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    dev = random.choice([0x7270e00, 0x8954400, 0x5b8d800, random.randrange(1 << 32)])
    put(mem, GP + 108, dev, 4)
    put(mem, SINK_EN, random.randrange(1 << 32), 4)
    sink0 = g(mem, SINK_EN, 4)
    divisor = {0x7270e00: 10, 0x8954400: 12, 0x5b8d800: 8}.get(dev, 0)
    divs.add(divisor)
    cfg = [0] * 32
    put(cfg, 12, 1, 4)
    put(cfg, 4, 1029, 2)
    put(cfg, 0, divisor, 2)
    exp = [("fill", 0x2000c038, 0, 384), ("fill", 0x2000c1b8, 0, 228),
           ("hw", 0x40010800, 0x1000, 24), ("hw", 0x40010800, 0x800, 72),
           ("memset", ("sp", -48), 0, 32),
           ("apply", 0x40006400, tuple(cfg))]
    evs = drive(0x12d92, {"sp": SP, "gp": GP, "ra": DONE}, mem)
    assert evs == exp, (hex(dev), evs, exp)
    assert g(mem, SINK_EN, 4) == (sink0 | 2)
    n += 1
res = {"cases": n, "divisors": sorted(divs)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
