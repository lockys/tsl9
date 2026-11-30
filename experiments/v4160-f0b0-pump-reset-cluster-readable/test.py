import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
P72 = 0x40000 + 72
S72 = 0xC0072
PUMP = 0x2000BF84
BF96 = 0x2000BF96


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


n = 0
# --- 0xF0B0 : tail provider+72(0x2000BF84, 0, 12) ---
for _ in range(5000):
    mem = {}
    wr(mem, P72, S72)
    pc, regs, _ = run(0xf0b0, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0},
                      mem, stops={S72, DONE}, limit=300)
    assert pc == S72, hex(pc)   # tail
    assert regs["a0"] & M == PUMP, hex(regs["a0"])
    assert regs["a1"] & M == 0 and regs["a2"] & M == 12
    n += 1

# --- 0xF0C6 : [0x2000BF96] = 0 ---
for _ in range(5000):
    mem = {BF96 & M: 0xAB}
    pc, regs, _ = run(0xf0c6, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0},
                      mem, stops={DONE}, limit=200)
    assert pc == DONE
    assert mem.get(BF96 & M) == 0
    n += 1

res = {"cases": n,
       "0xF0B0": "tail provider+72(0x2000BF84, 0, 12)",
       "0xF0C6": "[0x2000BF96] = 0"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
