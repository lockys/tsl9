import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
B = 0x40022000
R04 = B + 4; R0C = B + 12; R10 = B + 16; R14 = B + 20; R24 = B + 36
STOPS = {DONE}
K1 = 0x45670123; K2 = 0xCDEF89AB


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def call(entry, a0, mem):
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": a0}, mem, stops={DONE}, limit=200)
    assert pc == DONE, hex(pc)
    return mem


random.seed(0x18e90 & 0xffff)
n = 0
for _ in range(20000):
    # 0x18E90(data): [0x4002200C] = data
    data = random.randrange(1 << 32)
    mem = call(0x18e90, data, {})
    assert rw(mem, R0C) == data, (data, rw(mem, R0C))

    # 0x18E98(): unlock keys -> [+4]=K2, [+36]=K2 (final after writing K1 then K2)
    mem = call(0x18e98, 0, {})
    assert rw(mem, R04) == K2 and rw(mem, R24) == K2, (rw(mem, R04), rw(mem, R24))

    # 0x18EB6(): [+16] |= 0x8000
    old = random.randrange(1 << 32)
    mem = {}; wr(mem, R10, old)
    call(0x18eb6, 0, mem)
    assert rw(mem, R10) == (old | 0x8000), (old, rw(mem, R10))

    # 0x18EC4(addr): page erase (not-busy); [+14]=addr&~0xFF; [+16] final = (old|0x20000|64)&~0x20000
    addr = random.randrange(1 << 32); old2 = random.randrange(1 << 32)
    mem = {}; wr(mem, R10, old2); wr(mem, R0C, 0)   # [+12] bit0 clear = not busy
    call(0x18ec4, addr, mem)
    assert rw(mem, R14) == (addr & 0xFFFFFF00), (addr, rw(mem, R14))
    exp10 = ((old2 | 0x20000 | 64) & ~0x20000) & M
    assert rw(mem, R10) == exp10, (old2, rw(mem, R10), exp10)
    n += 1

res = {"cases": n,
       "0x18E90": "[0x4002200C] = data",
       "0x18E98": "unlock: [0x40022004]=K1 then K2; [0x40022024]=K1 then K2 (K1=0x45670123, K2=0xCDEF89AB)",
       "0x18EB6": "[0x40022010] |= 0x8000",
       "0x18EC4": "[0x40022010] |= 0x20000; [0x40022014]=addr&~0xFF; [0x40022010] |= 64; wait !busy; [0x40022010] &= ~0x20000"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
