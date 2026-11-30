import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP84 = GP + 84
GP265 = GP + 265; GP266 = GP + 266
CONN = 0x20005000
ACC82 = 0xcc82; ACC78 = 0xcc78


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def run_eda6(sub, g266, conn8, g265, cc82):
    mem = {}
    wr(mem, GP84, CONN)
    mem[(CONN + 8) & M] = conn8 & 0xff
    mem[GP266 & M] = g266 & 0xff
    mem[GP265 & M] = g265 & 0xff
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": sub}
    stops = {ACC82, ACC78, DONE}
    pc = 0xeda6
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 15
        if pc == DONE:
            term = ("ret",); break
        if pc == ACC82:
            regs["a0"] = cc82 & M; pc = regs["ra"]; continue
        if pc == ACC78:
            term = ("cc78", regs["a0"] & M); break
        raise AssertionError(hex(pc))
    return term, mem.get(GP266 & M, 0), mem.get(GP265 & M, 0)


def model(sub, g266, conn8, g265, cc82):
    g266 &= 0xff; g265 &= 0xff; s = sub & 0xff
    if g266 == s:
        return ("ret",), g266, g265
    g266 = s
    if (conn8 & 32) == 0:
        return ("ret",), g266, g265
    if sub != 0:
        g265 = ((cc82 & M) ^ 1) & 0xFF
        if g265 == 0:
            return ("ret",), g266, g265
        return ("cc78", 1), g266, g265
    else:
        if g265 != 0:
            return ("cc78", 0), g266, g265
        return ("ret",), g266, g265


random.seed(0xeda6)
n = 0
for _ in range(40000):
    sub = random.choice([0, 1, random.randrange(256)])
    g266 = random.choice([0, 1, sub, random.randrange(256)])
    conn8 = random.randrange(256)
    g265 = random.choice([0, random.randrange(1, 256)])
    cc82 = random.choice([0, 1, random.randrange(1 << 32)])
    got = run_eda6(sub, g266, conn8, g265, cc82)
    exp = model(sub, g266, conn8, g265, cc82)
    assert got == exp, (sub, g266, conn8, g265, cc82, got, exp)
    n += 1

res = {"cases": n,
       "0xEDA6": "if gp[266]==sub ret; gp[266]=sub; if !(conn[8]&32) ret; if sub!=0: "
                 "gp[265]=(0xCC82()^1)&0xFF; if gp[265]==0 ret; tail 0xCC78(1); "
                 "else: if gp[265] tail 0xCC78(0) else ret"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
