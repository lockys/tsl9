import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
FN = 0x5abc   # the function pointer passed in a5
STOPS = {FN, DONE}


def drive(gp365, r):
    mem = {GP + 365: gp365 & 0xff}
    ev = []
    pc, regs = 0x171c0, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0, "a5": FN}
    while True:
        pc, reg, _ = run(pc, regs, mem, stops=STOPS, limit=100)
        if pc == DONE:
            return reg["a0"] & M, ev
        if pc == FN:
            ev.append(("fn", reg["a0"], reg["a1"])); regs = dict(reg, a0=r); pc = reg["ra"]


random.seed(0x171c0 & 0xffff)
n = 0
for _ in range(20000):
    gp365 = random.randrange(256)
    r = random.randrange(1 << 32)
    ret, ev = drive(gp365, r)
    assert ev == [("fn", gp365, 1)], (gp365, ev)
    exp = ((((r * 10) & M) >> 4) + 50) & M
    assert ret == exp, (gp365, hex(r), ret, exp)
    n += 1

res = {"cases": n, "formula": "r = fn(gp[365], 1); return ((r*10 & 0xFFFFFFFF) >> 4) + 50"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
