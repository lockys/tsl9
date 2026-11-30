import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
R96 = PROV + 96; R96FN = 0xaaaa
GP365 = GP + 365
PADDR = {R96: R96FN}
STOPS = {R96FN, DONE}
M32 = 0xffffffff


def drive(gp365, raw):
    mem = dict(PADDR)
    mem[GP365] = gp365
    for i in range(4):
        mem[SP + 12 + i] = (DONE >> (8 * i)) & 0xff
    ev = []
    pc, regs = 0x171ba, {"sp": SP, "gp": GP, "ra": DONE}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return r["a0"], ev
        if pc == R96FN:
            ev.append((r["a0"], r["a1"])); regs = dict(r, a0=raw); pc = r["ra"]


random.seed(0x171ba & 0xffff)
n = 0
for _ in range(20000):
    gp365 = random.randrange(256)
    raw = random.randrange(1 << 20)
    ret, ev = drive(gp365, raw)
    assert ev == [(gp365, 1)], ev
    exp = ((((raw * 10) & M32) >> 4) + 50) & M32
    assert ret == exp, (gp365, raw, ret, exp)
    n += 1
res = {"cases": n, "formula": "(read96(gp365,1)*10 >> 4) + 50"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
