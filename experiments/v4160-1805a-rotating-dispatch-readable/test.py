import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C1802E = 0x1802e
G_IDX = 0x2000C926   # G1 index byte; also the mod-6 counter written back
G_FLG = 0x2000C925   # G2 flags byte
T = 0x1AB04
TW = [0xFFFFD58C, 0xFFFFD5C2, 0xFFFFD5D0, 0xFFFFD5DE, 0xFFFFD5D0, 0xFFFFD5DE]
STOPS = {C1802E, DONE}
# per-case (bit0 const, bit1 const), index -> case
CASE = {0: (0x110000, 0x440000), 1: (0x220000, 0x880000),
        2: (0x210000, 0x840000), 3: (0x120000, 0x480000),
        4: (0x210000, 0x840000), 5: (0x120000, 0x480000)}


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def drive(g1, g2, r1802e):
    mem = {}
    for i, w in enumerate(TW):
        wr(mem, T + 4 * i, w)
    mem[G_IDX] = g1 & 0xff
    mem[G_FLG] = g2 & 0xff
    ev = []
    pc, regs = 0x1805a, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return ev, mem.get(G_IDX, 0) & 0xff
        if pc == C1802E:
            ev.append(("1802e", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=r1802e); pc = r["ra"]


def model(g1, g2):
    if g1 > 5:
        a0 = 0
    else:
        b0, b1 = CASE[g1]
        a0 = 0
        if g2 & 1:
            a0 |= b0
        if g2 & 2:
            a0 |= b1
    return a0, (g1 + 1) % 6


random.seed(0x1805a & 0xffff)
n = 0
for _ in range(20000):
    g1 = random.choice([0, 1, 2, 3, 4, 5, 6, random.randrange(256)])
    g2 = random.randrange(256)
    r = random.randrange(1 << 32)
    ev, new_idx = drive(g1, g2, r)
    exp_a0, exp_new = model(g1, g2)
    assert ev == [("1802e", exp_a0, 200, 1)], (g1, g2, ev, exp_a0)
    assert new_idx == exp_new, (g1, new_idx, exp_new)
    n += 1

res = {"cases": n,
       "dispatch": "idx=[0x2000C926]; a0 from [0x2000C925] bits per case; 0x1802E(a0,200,1); [0x2000C926]=(idx+1)%6",
       "cases": {str(k): [hex(v[0]), hex(v[1])] for k, v in CASE.items()}}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
