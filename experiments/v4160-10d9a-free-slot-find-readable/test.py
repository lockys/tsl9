import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
S0 = 0x2000BFEE   # auipc(0x10d9c) + 594
S1 = 0x2000BFFA   # auipc(0x10dac) + 590
S2 = 0x2000C006   # auipc(0x10dba) + 588
STOPS = {DONE}
EMPTY = 0xFFFE


def drive(v0, v1, v2):
    mem = {}
    for a, v in ((S0, v0), (S1, v1), (S2, v2)):
        mem[a] = v & 0xff
        mem[a + 1] = (v >> 8) & 0xff
    pc, r, _ = run(0x10d9a, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=60)
    assert pc == DONE, hex(pc)
    return r["a0"] & M


random.seed(0x10d9a & 0xffff)
n = 0
for _ in range(20000):
    vs = [random.choice([EMPTY, random.randrange(1 << 16)]) for _ in range(3)]
    got = drive(*vs)
    if vs[0] == EMPTY:
        exp = 0
    elif vs[1] == EMPTY:
        exp = 1
    elif vs[2] == EMPTY:
        exp = 2
    else:
        exp = 3
    assert got == exp, (vs, got, exp)
    n += 1

res = {"cases": n,
       "find": "first of 3 slots (ids at 0x2000BFEE/0x2000BFFA/0x2000C006) whose id==0xFFFE -> index 0/1/2; else 3"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
