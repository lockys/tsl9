import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
F1 = 0x2000BF95
F2 = 0x2000BF93
F2C = 0x2000BF94
CONN = 0x20005000
AE20C = 0xe20c; A17BC4 = 0x17bc4; A167A6 = 0x167a6


def run_f14a(conn3, conn9, s95, s93, s94):
    mem = {(CONN + 3) & M: conn3 & 0xff, (CONN + 9) & M: conn9 & 0xff,
           F1 & M: s95 & 0xff, F2 & M: s93 & 0xff, F2C & M: s94 & 0xff}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": CONN}
    stops = {AE20C, A17BC4, A167A6, DONE}
    pc = 0xf14a
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1500)
        guard += 1; assert guard < 15
        if pc == DONE:
            break
        if pc == AE20C:
            events.append("e20c"); regs["a0"] = 0; pc = regs["ra"]
        elif pc == A17BC4:
            events.append(("17bc4", regs["a0"] & M)); regs["a0"] = 0; pc = regs["ra"]
        elif pc == A167A6:
            events.append(("167a6", regs["a0"] & M)); regs["a0"] = 0; pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))
    return events, mem.get(F1 & M), mem.get(F2 & M), mem.get(F2C & M)


def model(conn3, conn9, s95, s93, s94):
    s95 &= 0xff; s93 &= 0xff; s94 &= 0xff
    events = []
    f1 = conn3 & 1
    if s95 != f1:
        s95 = f1
        if f1 == 0:
            events.append("e20c")
        events.append(("17bc4", f1))
        events.append(("167a6", 83 if f1 == 0 else 82))
    f2 = (conn9 >> 5) & 1
    if s93 != f2:
        s93 = f2; s94 = f2
    return events, s95, s93, s94


random.seed(0xf14a)
n = 0
for _ in range(40000):
    conn3 = random.randrange(256); conn9 = random.randrange(256)
    s95 = random.choice([0, 1]); s93 = random.choice([0, 1]); s94 = random.randrange(256)
    got = run_f14a(conn3, conn9, s95, s93, s94)
    exp = model(conn3, conn9, s95, s93, s94)
    assert got == exp, (conn3, conn9, s95, s93, s94, got, exp)
    n += 1

res = {"cases": n,
       "0xF14A": "f1=conn[3]&1; if [0x2000BF95]!=f1: set, if f1==0 e20c(), 17bc4(f1), 167a6(f1?82:83); "
                 "f2=(conn[9]>>5)&1; if [0x2000BF93]!=f2: [0x2000BF93]=[0x2000BF94]=f2"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
