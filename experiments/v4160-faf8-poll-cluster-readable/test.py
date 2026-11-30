import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP284 = GP + 284; GP285 = GP + 285; GP286 = GP + 286; GP288 = GP + 288
P72 = 0x40000 + 72; S72 = 0xC0072
AA9DE = 0xa9de; A90B0 = 0x90b0; A9124 = 0x9124
CB_FB1E = 0xfb1e; CB_FB5E = 0xfb5e


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


random.seed(0xfaf8)
n = 0
# --- 0xFAF8 ---
for _ in range(5000):
    v = random.randrange(1 << 16); mem = {}
    run(0xfaf8, {"sp": SP, "gp": GP, "ra": DONE, "a0": v}, mem, stops={DONE}, limit=200)
    assert mem.get(GP284 & M) == (v & 0xff)
    n += 1
# --- 0xFAFE ---
for _ in range(5000):
    p = random.randrange(256); c = random.randrange(256)
    mem = {GP285 & M: p, GP286 & M: c}
    run(0xfafe, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=200)
    assert mem.get(GP286 & M) == p
    n += 1
# --- 0xFB0C ---
for _ in range(5000):
    mem = {}; wr(mem, P72, S72)
    pc, regs, _ = run(0xfb0c, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={S72, DONE}, limit=300)
    assert pc == S72 and regs["a0"] & M == GP284 and regs["a1"] & M == 0 and regs["a2"] & M == 3
    n += 1
# --- 0xFB1E ---
for _ in range(10000):
    r = random.choice([1, 7, 0, 2, random.randrange(256)])
    mem = {GP288 & M: random.randrange(256)}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {AA9DE, A90B0, A9124, DONE}
    pc = 0xfb1e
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
    if r == 1 or r == 7:
        assert term == ("cancel", CB_FB5E), term
    else:
        assert term == ("sched", CB_FB1E, 0, 1500, 0), term
        assert mem.get(GP288 & M) == 1
    n += 1

res = {"cases": n,
       "0xFAF8": "gp[284]=a0", "0xFAFE": "gp[286]=gp[285]", "0xFB0C": "tail provider+72(gp+284,0,3)",
       "0xFB1E": "r=0xA9DE(); if r==1||r==7 tail cancel(0xFB5E); else gp[288]=1, tail sched(0xFB1E,0,1500,0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
