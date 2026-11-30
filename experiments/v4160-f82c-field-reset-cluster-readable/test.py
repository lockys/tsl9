import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BF9A = 0x2000BF9A; BF93 = 0x2000BF93; BF94 = 0x2000BF94; BF90 = 0x2000BF90
P72 = 0x40000 + 72; S72 = 0xC0072


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


random.seed(0xf82c)
n = 0
# --- 0xF82C ---
for _ in range(5000):
    mem = {BF9A & M: random.randrange(256)}
    run(0xf82c, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=200)
    assert mem.get(BF9A & M) == 1
    n += 1
# --- 0xF838 ---
for _ in range(5000):
    p = random.randrange(256); c = random.randrange(256)
    mem = {BF93 & M: c, BF94 & M: p}
    run(0xf838, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=200)
    assert mem.get(BF94 & M) == c and mem.get(BF93 & M) == c
    n += 1
# --- 0xF84A ---
for _ in range(5000):
    mem = {}; wr(mem, P72, S72)
    pc, regs, _ = run(0xf84a, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={S72, DONE}, limit=300)
    assert pc == S72 and regs["a0"] & M == BF90 and regs["a1"] & M == 0 and regs["a2"] & M == 24
    n += 1

res = {"cases": n,
       "0xF82C": "[0x2000BF9A]=1", "0xF838": "[0x2000BF94]=[0x2000BF93]",
       "0xF84A": "tail provider+72(0x2000BF90, 0, 24)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
