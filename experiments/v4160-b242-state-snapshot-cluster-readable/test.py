import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP196 = GP + 196
BEEC = 0x2000BEEC
P72 = 0x40000 + 72
S72 = 0xC0072


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


random.seed(0xb242)
n = 0
# --- 0xB242 : tail provider+72(gp+196, 0, 3) ---
for _ in range(5000):
    mem = {}; wr(mem, P72, S72)
    pc, regs, _ = run(0xb242, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0},
                      mem, stops={S72, DONE}, limit=300)
    assert pc == S72, hex(pc)
    assert regs["a0"] & M == GP196 and regs["a1"] & M == 0 and regs["a2"] & M == 3
    n += 1

# --- 0xB5C6 : shift ---
for _ in range(5000):
    c0 = random.randrange(256); p0 = random.randrange(256)
    c1 = random.randrange(256); p1 = random.randrange(256)
    mem = {BEEC & M: c0, (BEEC + 1) & M: p0, (BEEC + 2) & M: c1, (BEEC + 3) & M: p1}
    pc, regs, _ = run(0xb5c6, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=200)
    assert pc == DONE
    assert mem.get((BEEC + 3) & M) == c1   # [0xBEEF] = [0xBEEE]
    assert mem.get((BEEC + 1) & M) == c0   # [0xBEED] = [0xBEEC]
    assert mem.get(BEEC & M) == c0 and mem.get((BEEC + 2) & M) == c1   # sources unchanged
    n += 1

# --- 0xB5E0 : tail provider+72(0x2000BEEC, 0, 16) ---
for _ in range(5000):
    mem = {}; wr(mem, P72, S72)
    pc, regs, _ = run(0xb5e0, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0},
                      mem, stops={S72, DONE}, limit=300)
    assert pc == S72, hex(pc)
    assert regs["a0"] & M == BEEC and regs["a1"] & M == 0 and regs["a2"] & M == 16
    n += 1

res = {"cases": n,
       "0xB242": "tail provider+72(gp+196, 0, 3)",
       "0xB5C6": "[0x2000BEEF]=[0x2000BEEE]; [0x2000BEED]=[0x2000BEEC]",
       "0xB5E0": "tail provider+72(0x2000BEEC, 0, 16)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
