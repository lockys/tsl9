import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP84 = GP + 84
CONN = 0x20005000
AD76C = 0xd76c; AFE1C = 0xfe1c


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def run_da36(a0, conn6, r):
    mem = {}
    wr(mem, GP84, CONN)
    mem[(CONN + 6) & M] = conn6 & 0xff
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": a0}
    stops = {AD76C, AFE1C, DONE}
    pc = 0xda36
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 15
        if pc == DONE:
            return ("ret",), events
        if pc == AD76C:
            events.append("d76c"); regs["a0"] = r & M; pc = regs["ra"]
        elif pc == AFE1C:
            return ("fe1c", regs["a0"] & M), events
        else:
            raise AssertionError(hex(pc))


def model(a0, conn6, r):
    if (conn6 & 0x80) == 0:
        return ("ret",), []
    if a0 != 0:
        return ("fe1c", 1), []
    if (conn6 & 0x10) == 0:
        return ("fe1c", 0), []
    if (r & M) == 0:
        return ("ret",), ["d76c"]
    return ("fe1c", 0), ["d76c"]


random.seed(0xda36)
n = 0
for _ in range(40000):
    a0 = random.choice([0, 1, random.randrange(256)])
    conn6 = random.randrange(256)
    r = random.choice([0, random.randrange(1, 256)])
    got = run_da36(a0, conn6, r)
    exp = model(a0, conn6, r)
    assert got == exp, (a0, conn6, r, got, exp)
    n += 1

res = {"cases": n,
       "0xDA36": "c=conn[6]; if !(c&0x80) ret; if a0 tail fe1c(1); elif !(c&0x10) tail fe1c(0); "
                 "elif d76c()==0 ret; else tail fe1c(0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
