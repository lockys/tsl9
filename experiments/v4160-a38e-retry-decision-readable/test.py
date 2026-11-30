import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
CNT = GP + 357
A8202 = 0x8202
AABF2 = 0xabf2


def run_inject(gp357, retA, retB):
    """Drive 0xA38E, injecting retA at the 0x8202 boundary and retB at 0xABF2."""
    mem = {CNT & M: gp357 & 0xFF}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {A8202, AABF2, DONE}
    pc = 0xa38e
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=2000)
        guard += 1
        assert guard < 20, "too many boundary hits"
        if pc == DONE:
            return regs["a0"] & M
        if pc == A8202:
            regs["a0"] = retA & M
            pc = regs["ra"]
        elif pc == AABF2:
            regs["a0"] = retB & M
            pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))


def model(gp357, retA, retB):
    n = (gp357 - 1) & 0xFF
    sA = retA & M
    if n > 1:
        return 0 if sA != 0 else 1
    sB = retB & M
    if sB != 0:
        return (sA & 1) if sA != 0 else 1
    return sA & 1


n = 0
for gp357 in range(256):
    for retA in (0, 1, 2, 0x100, 0xFFFFFFFF):
        for retB in (0, 1, 2):
            got = run_inject(gp357, retA, retB)
            exp = model(gp357, retA, retB)
            assert got == exp, (gp357, hex(retA), retB, got, exp)
            n += 1

res = {"cases": n,
       "0xA38E": "n=(uint8)gp[357]-1; sA=0x8202(); if n>1 return sA?0:1; "
                 "sB=0xABF2(); if sB return (sA? sA&1 : 1); return sA&1"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
