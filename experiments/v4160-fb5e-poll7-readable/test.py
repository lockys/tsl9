import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP288 = GP + 288; GP291 = GP + 291
AA9DE = 0xa9de; A90B0 = 0x90b0; A9124 = 0x9124
CB_FB5E = 0xfb5e; CB_FB1E = 0xfb1e


random.seed(0xfb5e)
n = 0
for _ in range(20000):
    r = random.choice([7, 0, 1, 2, random.randrange(256)])
    mem = {GP288 & M: random.randrange(256), GP291 & M: random.randrange(256)}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {AA9DE, A90B0, A9124, DONE}
    pc = 0xfb5e
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=500)
        guard += 1; assert guard < 10
        if pc == AA9DE:
            regs["a0"] = r & M; pc = regs["ra"]
        elif pc == A90B0:
            term = ("cancel", regs["a0"] & M); break
        elif pc == A9124:
            term = ("sched", regs["a0"] & M, regs["a1"] & M, regs["a2"] & M, regs["a3"] & M); break
        else:
            raise AssertionError(hex(pc))
    if r == 7:
        assert term == ("sched", CB_FB5E, 0, 1500, 0), term
        assert mem.get(GP288 & M) == 2 and mem.get(GP291 & M) == 0
    else:
        assert term == ("cancel", CB_FB1E), term
        assert mem.get(GP288 & M) == 0
    n += 1

res = {"cases": n,
       "0xFB5E": "r=0xA9DE(); if r==7 gp[288]=2,gp[291]=0,tail sched(0xFB5E,0,1500,0); "
                 "else gp[288]=0,tail cancel(0xFB1E)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
