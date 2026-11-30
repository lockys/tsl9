import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
FRAME = 0x20940000
G1, G2, ALT, SINK = 0x81aa, 0x821e, 0x16b7c, 0x18ca4
COPY = 0xe04c
PADDR = {PROV + 76: COPY}
STOPS = set(PADDR.values()) | {G1, G2, ALT, SINK}


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def sr(x):
    return ("sp", x - SP) if SP - 0x40 <= x <= SP else ("frame", x - FRAME) if FRAME <= x < FRAME + 32 else x


def drive(pc, regs, mem, g1, g2):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2")]
        ret = 0
        if pc == G1: evs.append("g1"); ret = g1
        elif pc == G2: evs.append(("g2", a[0])); ret = g2
        elif pc == ALT: evs.append(("alt", sr(a[0]))); return evs
        elif pc == COPY:
            evs.append(("copy", sr(a[0]), sr(a[1]), a[2]))
            for j in range(a[2]):
                mem[a[0] + j] = mem.get(a[1] + j, 0)
        elif pc == SINK:
            evs.append(("sink", a[0], tuple(mem.get(a[1] + j, 0) for j in range(11))))
            return evs
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(97)
n = 0
paths = set()
for _ in range(150000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    for i in range(16):
        mem[FRAME + i] = random.randrange(256)
    mem[FRAME + 2] = random.choice([0, 1, 5, 12, 20])      # payload len
    f01 = random.choice([1, 1, random.randrange(65536)])
    put(mem, FRAME, f01, 2)
    mem[FRAME + 11] = random.choice([0, 0, random.randrange(256)])
    g1 = random.choice([0, 0, 1])
    g2 = random.choice([0, 1, 1])
    f01v = mem[FRAME] | (mem[FRAME + 1] << 8)
    exp = ["g1"]
    if g1 == 0 and f01v != 1:
        paths.add("gate1")
    else:
        exp.append(("g2", 0))
        if g2 == 0:
            paths.add("gate2")
        elif mem[FRAME + 11] != 0:
            paths.add("alt"); exp.append(("alt", ("frame", 0)))
        else:
            paths.add("normal")
            ln = mem[FRAME + 2]
            exp.append(("copy", ("sp", -25), ("frame", 3), ln))
            # buf header: buf[0..1]=f01v, buf[2..3]=0, buf[8..9]=0, buf[10]=frame[2]
            hdr = [f01v & 0xff, (f01v >> 8) & 0xff, 0, 0, 0, 0, 0, 0, 0, 0, mem[FRAME + 2]]
            exp.append(("sink", 0x40006400, tuple(hdr)))
    evs = drive(0x12a08, {"a0": FRAME, "sp": SP, "gp": GP, "ra": DONE}, mem, g1, g2)
    assert evs == exp, (g1, g2, f01v, mem[FRAME + 11], evs, exp)
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
