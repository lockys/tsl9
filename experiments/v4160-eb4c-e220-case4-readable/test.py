import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
A155D0 = 0x155d0; A9124 = 0x9124; AC364 = 0xc364; ACCC2 = 0xccc2
A167A6 = 0x167a6; AE736 = 0xe736
CB_FE08 = 0xfe08


def run_case4(s0):
    mem = {}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0, "s0": s0, "s1": 0, "s2": 0}
    stops = {A155D0, A9124, AC364, ACCC2, A167A6, AE736, DONE}
    pc = 0xeb4c
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 15
        if pc == DONE:
            return ("ret",), events
        if pc == A155D0:
            events.append(("155d0", regs["a0"] & M)); regs["a0"] = 0; pc = regs["ra"]
        elif pc == AC364:
            events.append("c364"); regs["a0"] = 0; pc = regs["ra"]
        elif pc == ACCC2:
            events.append("ccc2"); regs["a0"] = 0; pc = regs["ra"]
        elif pc == A9124:
            return ("9124", regs["a0"] & M, regs["a1"] & M, regs["a2"] & M, regs["a3"] & M), events
        elif pc == A167A6:
            return ("167a6", regs["a0"] & M), events
        elif pc == AE736:
            return ("e736",), events
        else:
            raise AssertionError(hex(pc))


def model(s0):
    events = [("155d0", 255)]
    if s0 == 55:
        return ("9124", CB_FE08, 0, 200, 0), events
    if s0 == 56:
        events.append("c364"); return ("167a6", 64), events
    if s0 == 68:
        events.append("ccc2"); return ("167a6", 74), events
    return ("e736",), events


random.seed(0xeb4c)
n = 0
for _ in range(20000):
    s0 = random.choice([55, 56, 68, 0, 1, 54, 57, 69, random.randrange(256)])
    got = run_case4(s0)
    exp = model(s0)
    assert got == exp, (s0, got, exp)
    n += 1

res = {"cases": n,
       "0xEB4C": "pre_155d0(255); s0==55 -> tail 9124(0xFE08,0,200,0); s0==56 -> c364(), tail 167a6(64); "
                 "s0==68 -> ccc2(), tail 167a6(74); else tail e736()"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
