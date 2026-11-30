import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
DST = 0x20010000
SRC = 0x20011000


def wh(mem, a, v):
    mem[a & M] = v & 0xff
    mem[(a + 1) & M] = (v >> 8) & 0xff


def rh(mem, a):
    return (mem.get(a & M, 0) | (mem.get((a + 1) & M, 0) << 8)) & 0xFFFF


random.seed(0x196c4 & 0xffff)
n = 0
for _ in range(20000):
    # fill dst and src with random halfwords across the touched ranges
    mem = {}
    dst0 = random.randrange(1 << 16)
    dst28 = random.randrange(1 << 16)
    wh(mem, DST + 0, dst0)
    wh(mem, DST + 28, dst28)
    wh(mem, DST + 16, random.randrange(1 << 16))
    src = {off: random.randrange(1 << 16) for off in (0, 2, 4, 6, 8, 10, 12, 14, 16)}
    for off, v in src.items():
        wh(mem, SRC + off, v)

    pc, r, _ = run(0x196c4, {"sp": SP, "gp": GP, "ra": DONE, "a0": DST, "a1": SRC},
                   mem, stops={DONE}, limit=500)
    assert pc == DONE, hex(pc)

    folded = 0
    for off in (0, 2, 4, 6, 8, 10, 12, 14):
        folded |= src[off]
    exp0 = ((dst0 & 0x3040) | folded) & 0xFFFF
    assert rh(mem, DST + 0) == exp0, ("dst0", hex(rh(mem, DST + 0)), hex(exp0))
    assert rh(mem, DST + 28) == (dst28 & ~0x800) & 0xFFFF, ("dst28", hex(rh(mem, DST + 28)))
    assert rh(mem, DST + 16) == src[16], ("dst16", hex(rh(mem, DST + 16)), hex(src[16]))
    n += 1

res = {"cases": n,
       "0x196C4": "dst[0]=(dst[0]&0x3040)|OR(src@0,2..14); dst[28]&=~0x800; dst[16]=src[16]"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
