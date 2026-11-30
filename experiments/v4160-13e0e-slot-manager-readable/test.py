import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BASE = 0x2000C794
# slot0: key@+2 b4@+4 b5@+5 ; slot1: key@+6 b4@+8 b5@+9
S0K = BASE + 2; S0B4 = BASE + 4; S0B5 = BASE + 5
S1K = BASE + 6; S1B4 = BASE + 8; S1B5 = BASE + 9
FREE = 0xFFFE


def wh(mem, a, v):
    mem[a & M] = v & 0xff
    mem[(a + 1) & M] = (v >> 8) & 0xff


def rh(mem, a):
    return (mem.get(a & M, 0) | (mem.get((a + 1) & M, 0) << 8)) & 0xFFFF


def rb(mem, a):
    return mem.get(a & M, 0)


def setup(s0k, s0b4, s0b5, s1k, s1b4, s1b5):
    mem = {}
    wh(mem, S0K, s0k); mem[S0B4 & M] = s0b4 & 0xff; mem[S0B5 & M] = s0b5 & 0xff
    wh(mem, S1K, s1k); mem[S1B4 & M] = s1b4 & 0xff; mem[S1B5 & M] = s1b5 & 0xff
    return mem


def model(key, mode, s):
    k = key & 0xFFFF
    s0k, s0b4, s0b5, s1k, s1b4, s1b5 = s
    if mode == 2:
        if s0k == FREE:
            s0k, s0b4, s0b5 = k, 0, 0
        elif s1k == FREE:
            s1k, s1b4, s1b5 = k, 0, 0
    elif mode == 1:
        if s0k == k:
            s0b4, s0b5 = 1, 0
        elif s1k == k:
            s1b4, s1b5 = 1, 0
    else:
        if s0k == k:
            s0k, s0b4, s0b5 = FREE, 0, 0
        elif s1k == k:
            s1k, s1b4, s1b5 = FREE, 0, 0
    return (s0k, s0b4, s0b5, s1k, s1b4, s1b5)


random.seed(0x13e0e)
n = 0
keypool = [FREE, 0x1111, 0x2222, 0x3333]
for _ in range(40000):
    key = random.choice(keypool + [random.randrange(0x10000)])
    mode = random.choice([0, 1, 2, 3])
    s = (random.choice(keypool), random.randrange(256), random.randrange(256),
         random.choice(keypool), random.randrange(256), random.randrange(256))
    mem = setup(*s)
    pc, regs, _ = run(0x13e0e, {"sp": SP, "gp": GP, "ra": DONE, "a0": key, "a1": mode},
                      mem, stops={DONE}, limit=500)
    assert pc == DONE, hex(pc)
    got = (rh(mem, S0K), rb(mem, S0B4), rb(mem, S0B5),
           rh(mem, S1K), rb(mem, S1B4), rb(mem, S1B5))
    exp = model(key, mode, s)
    assert got == exp, (hex(key), mode, s, got, exp)
    n += 1

res = {"cases": n,
       "0x13E0E": "2-slot manager @0x2000C794 (key@+2/+6, flag@+4/+8): mode2 add to first free slot; "
                  "mode1 mark matching slot flag=1; else remove matching slot (key=0xFFFE)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
