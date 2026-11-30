import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
Q821E = 0x821e; Q829E = 0x829e
GP352 = GP + 352
STOPS = {Q821E, Q829E, DONE}
MASK = 0xffffffff


def model(b012, hi, gp352):
    s = ((gp352[5] << 8) | (gp352[2] << 3)) & MASK
    s = (s | gp352[3]) & MASK
    s = (s | (gp352[0] << 2)) & MASK
    s = (s | (gp352[1] << 1)) & MASK
    s = (s | (hi << 16)) & MASK
    out = ((b012[2] << 29) | (b012[0] << 31) | (b012[1] << 30)) & MASK
    out = (out | s) & MASK
    return out


def drive(b012, hi, gp352):
    mem = {}
    for i, b in enumerate(gp352):
        mem[GP352 + i] = b
    it821 = iter(b012)
    pc = 0x14cc8
    regs = {"sp": SP, "gp": GP, "ra": DONE}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return r["a0"]
        if pc == Q821E:
            regs = dict(r, a0=next(it821)); pc = r["ra"]
        elif pc == Q829E:
            regs = dict(r, a0=hi); pc = r["ra"]


random.seed(148200)
n = 0
for _ in range(20000):
    b012 = [random.randrange(1 << 16) for _ in range(3)]
    hi = random.randrange(1 << 16)
    gp352 = [random.randrange(256) for _ in range(6)]
    got = drive(b012, hi, gp352)
    exp = model(b012, hi, gp352)
    assert got == exp, (b012, hi, gp352, hex(got), hex(exp))
    n += 1
res = {"cases": n, "bits": "821E(0/1/2)@31/30/29, 829E<<16, gp352 low bits"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
