import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
INFO_LO = 0x1FFFF7E8
INFO_HI = 0x1FFFF7EC


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


random.seed(0x18f56 & 0xffff)
n = 0
for _ in range(20000):
    lo = random.randrange(1 << 32)
    hi = random.randrange(1 << 32)
    out = 0x20010000
    mem = {}
    wr(mem, INFO_LO, lo)
    wr(mem, INFO_HI, hi)

    pc, r, _ = run(0x18f56, {"sp": SP, "gp": GP, "ra": DONE, "a0": out},
                   mem, stops={DONE}, limit=200)
    assert pc == DONE, hex(pc)

    # expected 6-byte little-endian id: 4 bytes from lo, 2 bytes from hi
    exp = [(lo >> (8 * i)) & 0xff for i in range(4)] + \
          [(hi >> (8 * i)) & 0xff for i in range(2)]
    got = [mem.get((out + i) & M, 0) for i in range(6)]
    assert got == exp, (hex(lo), hex(hi), got, exp)
    # byte 6 must be untouched
    assert (out + 6) & M not in mem
    n += 1

res = {"cases": n,
       "0x18F56": "read 6-byte device id: out[0..3]=[0x1FFFF7E8] LE, out[4..5]=[0x1FFFF7EC] low half LE"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
