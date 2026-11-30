import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
R7000 = 0x40007000          # 0x19076 word
R21020 = 0x40021020         # 0x1909e byte / 0x190da,0x190e6 word
R21024 = 0x40021024         # 0x190c6 word


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a, n=4):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(n)) & ((1 << (8 * n)) - 1)


def call(entry, a0, pre_addr=None, pre_val=0, pre_n=4):
    mem = {}
    if pre_addr is not None:
        wr(mem, pre_addr, pre_val, pre_n)
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": a0}, mem, stops={DONE}, limit=60)
    assert pc == DONE, hex(pc)
    return mem


random.seed(0x19076 & 0xffff)
n = 0
for _ in range(20000):
    # 0x19076: set/clear bit8 (0x100) at 0x40007000 word
    r = random.randrange(1 << 32); f = random.randrange(2)
    mem = call(0x19076, f, R7000, r)
    exp = (r | 0x100) if f else (r & ~0x100)
    assert rw(mem, R7000) == (exp & M), ("19076", hex(r), f)

    # 0x1909e: byte at 0x40021020 = {1:1, 4:5, else:0}
    sel = random.choice([0, 1, 2, 3, 4, 5, 99])
    b0 = random.randrange(256)
    mem = call(0x1909e, sel, R21020, b0, 1)
    expb = 1 if sel == 1 else (5 if sel == 4 else 0)
    assert mem.get(R21020, 0) == expb, ("1909e", sel, mem.get(R21020))

    # 0x190c6: set/clear bit0 at 0x40021024 word
    r = random.randrange(1 << 32); f = random.randrange(2)
    mem = call(0x190c6, f, R21024, r)
    exp = (r | 1) if f else (r & ~1)
    assert rw(mem, R21024) == (exp & M), ("190c6", hex(r), f)

    # 0x190da: OR a0 into word at 0x40021020
    r = random.randrange(1 << 32); v = random.randrange(1 << 32)
    mem = call(0x190da, v, R21020, r)
    assert rw(mem, R21020) == ((r | v) & M), ("190da", hex(r), hex(v))

    # 0x190e6: set/clear bit15 (0x8000) at 0x40021020 word (nonzero=set)
    r = random.randrange(1 << 32); f = 0 if random.random() < 0.5 else random.randrange(1, 1 << 32)
    mem = call(0x190e6, f, R21020, r)
    exp = (r | 0x8000) if f != 0 else (r & ~0x8000)
    assert rw(mem, R21020) == (exp & M), ("190e6", hex(r), f)
    n += 1

res = {"cases": n,
       "0x19076": "[0x40007000] bit8 = flag",
       "0x1909e": "[0x40021020].b = {1->1,4->5,else 0}",
       "0x190c6": "[0x40021024] bit0 = flag",
       "0x190da": "[0x40021020] |= bits",
       "0x190e6": "[0x40021020] bit15 = (a0!=0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
