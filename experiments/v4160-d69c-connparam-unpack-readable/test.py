import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
CONN = 0x20005000
P244 = GP + 244; P246 = GP + 246; P248 = GP + 248; P250 = GP + 250
P252 = GP + 252; P256 = GP + 256
A13C4E = 0x13c4e
P72 = 0x40000 + 72; S72 = 0xC0072


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def wh(mem, a, v):
    mem[a & M] = v & 0xff; mem[(a + 1) & M] = (v >> 8) & 0xff


def rh(mem, a):
    return (mem.get(a & M, 0) | (mem.get((a + 1) & M, 0) << 8)) & 0xFFFF


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def extract(conn):
    f0 = ((conn[4] >> 4) | ((conn[5] & 63) << 4)) & 0x3FF
    f1 = ((conn[6] << 2) | (conn[5] >> 6)) & 0x3FF
    f2 = (((conn[8] & 3) << 8) | conn[7]) & 0x3FF
    f3 = (((conn[9] & 15) << 6) | (conn[8] >> 2)) & 0x3FF
    return f0, f1, f2, f3


random.seed(0xd69c)
n = 0
for _ in range(30000):
    conn = {i: random.randrange(256) for i in range(4, 10)}
    f0, f1, f2, f3 = extract([0, 0, 0, 0] + [conn[i] for i in range(4, 10)])
    # stored copies: sometimes equal (no change), sometimes different
    if random.random() < 0.3:
        s = (f0, f1, f2, f3)
    else:
        s = (random.randrange(0x10000), random.randrange(0x10000),
             random.randrange(0x10000), random.randrange(0x10000))
    mem = {}
    for i in range(4, 10):
        mem[(CONN + i) & M] = conn[i]
    wh(mem, P244, s[0]); wh(mem, P246, s[1]); wh(mem, P248, s[2]); wh(mem, P250, s[3])
    spill0 = random.randrange(1 << 32)
    wr(mem, P256, spill0)
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": CONN}
    pc, regs, _ = run(0xd69c, regs, mem, stops={A13C4E, DONE}, limit=2000)
    changed = not (s == (f0, f1, f2, f3))
    if not changed:
        assert pc == DONE
    else:
        assert pc == A13C4E, hex(pc)
        assert rh(mem, P244) == f0 and rh(mem, P246) == f1 and rh(mem, P248) == f2 and rh(mem, P250) == f3
        packed = (f0 | (f1 << 10) | (f2 << 20) | ((f3 & 3) << 30)) & M
        assert rw(mem, P252) == packed, (hex(rw(mem, P252)), hex(packed))
        spill = (spill0 & ~0xFF) | ((f3 >> 2) & 0xFF)
        assert rw(mem, P256) == (spill & M), (hex(rw(mem, P256)), hex(spill))
    n += 1

# --- 0xD754 / 0xD75A ---
for _ in range(3000):
    pc, r, _ = run(0xd754, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {}, stops={DONE}, limit=200)
    assert (r["a0"] & M) == (P252 & M)
    mem = {}; wr(mem, P72, S72)
    pc, regs, _ = run(0xd75a, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={S72, DONE}, limit=300)
    assert pc == S72 and regs["a0"] & M == (P252 & M) and regs["a1"] & M == 0 and regs["a2"] & M == 5
    n += 2

res = {"cases": n,
       "0xD69C": "unpack 4x10-bit from conn[4..9]; change-detect vs gp[244/246/248/250]; "
                 "on change store + pack gp[252]=f0|f1<<10|f2<<20|(f3&3)<<30, gp[256] low byte=f3>>2, "
                 "tail 0x13C4E",
       "0xD754": "&gp[252]", "0xD75A": "tail provider+72(gp+252, 0, 5)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
