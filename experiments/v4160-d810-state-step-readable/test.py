import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BF80 = 0x2000BF80; BF72 = 0x2000BF6E
AD7D4 = 0xd7d4; AF82C = 0xf82c


def run_d810(s, lat0):
    mem = {BF80 & M: s & 0xff, BF72 & M: lat0 & 0xff}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {AD7D4, AF82C, DONE}
    pc = 0xd810
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 15
        if pc == DONE:
            break
        if pc == AD7D4:
            events.append(("d7d4", regs["a0"] & M)); regs["a0"] = 0; pc = regs["ra"]
        elif pc == AF82C:
            events.append("f82c"); regs["a0"] = 0; pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))
    return events, mem.get(BF80 & M), mem.get(BF72 & M)


random.seed(0xd810)
n = 0
for _ in range(40000):
    s = random.choice([0, 24, 25, 26, 27, random.randrange(1, 20), random.randrange(20, 24), random.randrange(256)])
    lat0 = random.randrange(256)
    events, pend, lat = run_d810(s, lat0)
    exp_ev = []
    exp_lat = lat0
    if s == 24:
        exp_ev = [("d7d4", 0)]
    elif s == 25:
        exp_ev = ["f82c"]
    elif s == 26:
        exp_ev = [("d7d4", 1)]
    elif 1 <= s <= 19:
        exp_lat = s
    assert events == exp_ev, (s, events, exp_ev)
    assert pend == 0
    assert lat == exp_lat, (s, lat0, lat, exp_lat)
    n += 1

res = {"cases": n,
       "0xD810": "s=[0x2000BF80]; s==24 d7d4(0); s==25 f82c(); s==26 d7d4(1); 1<=s<=19 [0x2000BF6E]=s; "
                 "[0x2000BF80]=0"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
