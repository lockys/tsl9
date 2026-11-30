import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP357 = GP + 357
GP272 = GP + 272
AD052 = 0xd052; A8202 = 0x8202; A81B0 = 0x81b0
AD05C = 0xd05c; A9FC8 = 0x9fc8; A9508 = 0x9508


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def run_e1a6(gp357, last272, d052r, s8202, now):
    mem = {}
    mem[GP357 & M] = gp357 & 0xff
    wr(mem, GP272, last272)
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {AD052, A8202, A81B0, AD05C, A9FC8, A9508, DONE}
    pc = 0xe1a6
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1500)
        guard += 1; assert guard < 20
        if pc == DONE:
            return ("ret",), events, rw(mem, GP272)
        if pc == AD052:
            events.append("d052"); regs["a0"] = d052r & M; pc = regs["ra"]
        elif pc == A8202:
            events.append("8202"); regs["a0"] = s8202 & M; pc = regs["ra"]
        elif pc == A81B0:
            events.append("81b0"); regs["a0"] = now & M; pc = regs["ra"]
        elif pc == AD05C:
            events.append(("d05c", regs["a0"] & M, regs["a1"] & M, regs["a2"] & M))
            regs["a0"] = 0; pc = regs["ra"]
        elif pc == A9FC8:
            events.append("9fc8"); regs["a0"] = 0; pc = regs["ra"]
        elif pc == A9508:
            return ("9508",), events, rw(mem, GP272)
        else:
            raise AssertionError(hex(pc))


def model(gp357, last272, d052r, s8202, now):
    if ((gp357 - 1) & 0xFF) > 3:
        return ("ret",), [], last272 & M
    ev = ["d052"]
    if (d052r & M) != 4:
        return ("9508",), ev, last272 & M
    ev.append("8202")
    if (s8202 & M) == 0:
        return ("9508",), ev, last272 & M
    ev.append("81b0")
    elapsed = (now - last272) & M
    if elapsed > 1999:
        ev += [("d05c", 3, 15, 1), "9fc8"]
    return ("ret",), ev, now & M


random.seed(0xe1a6)
n = 0
for _ in range(40000):
    gp357 = random.choice([0, 1, 2, 3, 4, random.randrange(256)])
    last272 = random.randrange(1 << 32)
    d052r = random.choice([4, 0, 1, random.randrange(256)])
    s8202 = random.choice([0, random.randrange(1, 256)])
    now = random.choice([last272, (last272 + 2000) & M, (last272 + 1999) & M, random.randrange(1 << 32)])
    got = run_e1a6(gp357, last272, d052r, s8202, now)
    exp = model(gp357, last272, d052r, s8202, now)
    assert got == exp, (gp357, hex(last272), d052r, s8202, hex(now), got, exp)
    n += 1

res = {"cases": n,
       "0xE1A6": "if (gp[357]-1)&0xFF>3 ret; if d052()!=4 tail 9508(); if 8202()==0 tail 9508(); "
                 "now=81b0(); if (now-gp[272])>1999: d05c(3,15,1), 9fc8(); gp[272]=now"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
