import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
SRC = 0x20940000
FILL, COPY, PROC = 0xe048, 0xe04c, 0x18ba2
PADDR = {PROV + 72: FILL, PROV + 76: COPY}
STOPS = set(PADDR.values()) | {PROC}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem):
    entries = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=6000)
        if pc == DONE:
            return entries
        a = [r[x] for x in ("a0", "a1", "a2")]
        if pc == FILL:
            for j in range(a[2]):
                mem[a[0] + j] = a[1] & 0xff
        elif pc == COPY:
            for j in range(a[2]):
                mem[a[0] + j] = mem.get(a[1] + j, 0)
        else:  # PROC: record 20-byte entry struct
            entries.append(tuple(mem.get(a[0] + j, 0) for j in range(20)))
        regs = dict(r, a0=0)
        pc = r["ra"]


random.seed(96)
n = 0
lens = set()
for _ in range(40000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    src = [random.randrange(256) for _ in range(120)]
    for i, b in enumerate(src):
        mem[SRC + i] = b
    length = random.choice([112, 112, 56, 0, 200, random.randrange(300)])
    lens.add(min(length, 112) if length <= 112 else 112)
    nbytes = 112 if length > 112 else (length & 0xff)
    buf = (src[:nbytes] + [0] * 112)[:112]
    exp = []
    for i in range(14):
        p = buf[8 * i:8 * i + 8]
        v = [((p[2 * k] | (p[2 * k + 1] << 8)) << 5) & 0xffff for k in range(4)]
        ent = []
        for x in v:
            ent += [x & 0xff, (x >> 8) & 0xff]       # v[0..3] little-endian
        ent += [0, 0, i, 1, 0, 0, 0, 0, 1, 0, 0, 0]   # z0,z1,index,one, z2[4], one32
        exp.append(tuple(ent))
    entries = drive(0x128fe, {"a0": SRC, "a1": length, "sp": SP, "gp": GP, "ra": DONE}, mem)
    assert entries == exp, (length, entries[:2], exp[:2])
    n += 1
res = {"cases": n, "clamped_lengths": sorted(lens)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
