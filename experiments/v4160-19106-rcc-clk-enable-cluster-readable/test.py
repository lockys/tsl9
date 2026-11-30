import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
AHBENR = 0x40021014
APB2ENR = 0x40021018


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def call(entry, mask, en, mem):
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": mask, "a1": en},
                   mem, stops={DONE}, limit=300)
    assert pc == DONE, hex(pc)


random.seed(0x19106 & 0xffff)
n = 0
for entry, reg in [(0x19106, AHBENR), (0x19124, APB2ENR)]:
    for _ in range(10000):
        mask = random.randrange(1 << 32)
        en = random.choice([0, random.randrange(1, 1 << 32)])
        old = random.randrange(1 << 32)
        mem = {}; wr(mem, reg, old)
        call(entry, mask, en, mem)
        exp = ((old | mask) if en else (old & ~mask)) & M
        assert rw(mem, reg) == exp, (hex(entry), hex(mask), en, hex(rw(mem, reg)), hex(exp))
        n += 1

res = {"cases": n,
       "0x19106": "RCC_AHBENR [0x40021014] |= mask (enable) / &= ~mask (disable)",
       "0x19124": "RCC_APB2ENR [0x40021018] |= mask (enable) / &= ~mask (disable)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
