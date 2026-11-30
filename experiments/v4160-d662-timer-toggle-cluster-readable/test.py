import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP240 = GP + 240; GP241 = GP + 241
P72 = 0x40000 + 72; S72 = 0xC0072
A9124 = 0x9124; A90B0 = 0x90b0
CB_D50A = 0xd50a


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


random.seed(0xd662)
n = 0
# --- 0xD662 ---
for _ in range(5000):
    v = random.randrange(256)
    pc, r, _ = run(0xd662, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {GP241 & M: v}, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == v
    n += 1

# --- 0xD668 ---
for _ in range(15000):
    a0 = random.choice([0, 1, random.randrange(256)])
    pc, regs, _ = run(0xd668, {"sp": SP, "gp": GP, "ra": DONE, "a0": a0}, {}, stops={A9124, A90B0, DONE}, limit=300)
    if a0 != 0:
        assert pc == A9124, hex(pc)
        assert regs["a0"] & M == CB_D50A and regs["a1"] & M == 0 and regs["a2"] & M == 500 and regs["a3"] & M == 0
    else:
        assert pc == A90B0, hex(pc)
        assert regs["a0"] & M == CB_D50A
    n += 1

# --- 0xD68A ---
for _ in range(5000):
    mem = {}; wr(mem, P72, S72)
    pc, regs, _ = run(0xd68a, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={S72, DONE}, limit=300)
    assert pc == S72 and regs["a0"] & M == GP240 and regs["a1"] & M == 0 and regs["a2"] & M == 2
    n += 1

res = {"cases": n,
       "0xD662": "(uint8)gp[241]",
       "0xD668": "a0 -> sched(0xD50A,0,500,0); else cancel(0xD50A)",
       "0xD68A": "tail provider+72(gp+240, 0, 2)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
