import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; COPY = 0x4c000
A7EC, A7E8, REC = 0x1ffff7ec, 0x1ffff7e8, (0x8078000 - 1280) & M
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def crc_step(c, b):
    c ^= b << 8
    for _ in range(8): c = ((c << 1) ^ 0x1021) & 0xffff if c & 0x8000 else (c << 1) & 0xffff
    return c
def uid_crc(u):
    crc = 0x5aa5; s = 0
    for b in u[:12]:
        s = (s + b) & 0xff; crc = crc_step(crc, b); crc = crc_step(crc, s); crc = crc_step(crc, crc & 0xff)
    return crc
def drive(pc, regs, mem):
    copies = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, COPY}, limit=20000)
        if pc == DONE: return copies, r
        d, s, l = r["a0"], r["a1"], r["a2"]; copies.append((d, s, l))
        for j in range(l): mem[d+j] = mem.get(s+j, 0)
        regs = dict(r, a0=0); pc = r["ra"]
random.seed(16); n = 0
for _ in range(3000):
    mem = {}; put(mem, 0x4004c, COPY, 4)
    # the two source windows overlap in memory (0x1FFFF7E8..7ED vs 0x1FFFF7EC..7F3): build memory first, derive the identity
    for i in range(12): mem[A7E8+i] = random.randrange(256)
    uid = [mem[A7EC+i] for i in range(8)] + [mem[A7E8+i] for i in range(6)]
    base = {"sp": 0x30000000, "gp": GP, "ra": DONE}
    # crc step
    c, b = random.getrandbits(16), random.randrange(256)
    _, r = drive(0x9290, dict(base, a0=c, a1=b), dict(mem)); assert r["a0"] == crc_step(c, b)
    # uid read
    dst = 0x20500000; m = dict(mem); cp, r = drive(0x92ba, dict(base, a0=dst), m)
    assert cp == [(dst, A7EC, 8), (dst+8, A7E8, 6)] and [m[dst+i] for i in range(14)] == uid
    # mismatch
    buf = 0x20510000; bb = list(uid); ln = random.choice([14, 14, 13, 15, 0])
    if random.random() < .4: bb[random.randrange(14)] ^= 1 << random.randrange(8)
    m = dict(mem)
    for i, v in enumerate(bb): m[buf+i] = v
    cp, r = drive(0x92f2, dict(base, a0=buf, a1=ln), m)
    assert r["a0"] == (0 if ln == 14 and bb == uid else 1) and (len(cp) == (2 if ln == 14 else 0))
    # crc + tag
    m = dict(mem); cp, r = drive(0x9334, dict(base), m); assert r["a0"] == uid_crc(uid)
    rec = [random.randrange(256) for _ in range(8)]
    if random.random() < .5: rec[2], rec[3] = uid_crc(uid) & 0xff, uid_crc(uid) >> 8
    m = dict(mem)
    for i, v in enumerate(rec): m[REC+i] = v
    put(m, 0x40000+76, COPY, 4)
    cp, r = drive(0x937e, dict(base), m)
    assert cp[0] == (0x30000000-64, REC, 8)   # 0x9e84 reads the 8-byte record with the same copy provider
    assert m[GP+167] == int((rec[2] | rec[3] << 8) == uid_crc(uid))
    n += 1
res = {"cases": n}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
