import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
# entry -> target register
FNS = {0x19142: 0x4002101C, 0x19160: 0x4002100C, 0x1917e: 0x40021010}


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


random.seed(0x19142 & 0xffff)
n = 0
for _ in range(20000):
    for entry, reg in FNS.items():
        cur = random.randrange(1 << 32)
        mask = random.randrange(1 << 32)
        flag = random.randrange(2)
        mem = {}; wr(mem, reg, cur)
        pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": mask, "a1": flag},
                       mem, stops={DONE}, limit=40)
        assert pc == DONE, hex(pc)
        exp = (cur | mask) if flag else (cur & ~mask)
        assert rw(mem, reg) == (exp & M), (hex(entry), hex(cur), hex(mask), flag)
    n += 1

res = {"cases": n,
       "0x19142": "[0x4002101C] = flag ? (v|mask) : (v & ~mask)",
       "0x19160": "[0x4002100C] = flag ? (v|mask) : (v & ~mask)",
       "0x1917E": "[0x40021010] = flag ? (v|mask) : (v & ~mask)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
