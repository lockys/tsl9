import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C90B0 = 0x90b0
PTR = 0x20006300
GFLAG = 0x2000BFB8   # auipc(0x1061c) - 1636
SELF = 0x1061C
STOPS_PRED = {DONE}
STOPS_ARM = {C90B0, DONE}


def run_pred(entry, a0, d):
    mem = {(PTR + i): d[i] for i in d}
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": a0}, mem, stops=STOPS_PRED, limit=60)
    assert pc == DONE, hex(pc)
    return r["a0"] & M


random.seed(0x105d0 & 0xffff)
n = 0
for _ in range(20000):
    d = {i: random.randrange(256) for i in range(0, 12)}

    def hw(o):
        return d[o] | (d[o + 1] << 8)

    # 0x105D0: 1 if ptr[7]==0 and ptr[8:10]==0 and ptr[10]==0
    got = run_pred(0x105d0, PTR, d)
    exp = 1 if d[7] == 0 and hw(8) == 0 and d[10] == 0 else 0
    assert got == exp, ("105d0", got, exp)

    # 0x105EC: if ptr[4]>14 -> 0; else 1 if (ptr[5]&0xDF)==16 or ptr[5]==32 or ptr[5]==244
    got = run_pred(0x105ec, PTR, d)
    if d[4] > 14:
        exp = 0
    else:
        exp = 1 if ((d[5] & 0xDF) == 16 or d[5] == 32 or d[5] == 244) else 0
    assert got == exp, ("105ec", d[4], d[5], got, exp)
    n += 1

# 0x1061C: clear [0x2000BFB8], tail-call 0x90B0(&0x1061C)
mem = {GFLAG: 0x77}
pc, r, _ = run(0x1061c, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops=STOPS_ARM, limit=60)
assert pc == C90B0, hex(pc)
assert r["a0"] == SELF, hex(r["a0"])
assert mem.get(GFLAG, 0xff) == 0, mem.get(GFLAG)

res = {"cases": n,
       "0x105D0": "1 if ptr[7]==0 and ptr[8:10]==0 and ptr[10]==0",
       "0x105EC": "if ptr[4]>14: 0; else 1 if (ptr[5]&0xDF)==16 or ptr[5]==32 or ptr[5]==244",
       "0x1061C": "[0x2000BFB8]=0; tailcall 0x90B0(&0x1061C)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
