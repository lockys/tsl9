import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP172 = GP + 172
P72 = 0x40000 + 72
S72 = 0xC0072
A_A204 = 0xa204


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


n = 0
# --- 0xA37C : tail provider+72(gp+172, 0, 5) ---
for _ in range(5000):
    mem = {}
    wr(mem, P72, S72)
    pc, regs, _ = run(0xa37c, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0},
                      mem, stops={S72, DONE}, limit=300)
    assert pc == S72, hex(pc)         # tail call
    assert regs["a0"] & M == GP172, hex(regs["a0"])
    assert regs["a1"] & M == 0 and regs["a2"] & M == 5
    n += 1

# --- 0xA2EA : tail 0xA204(1) ---
for _ in range(5000):
    mem = {}
    pc, regs, _ = run(0xa2ea, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0},
                      mem, stops={A_A204, DONE}, limit=300)
    assert pc == A_A204, hex(pc)
    assert regs["a0"] & M == 1
    n += 1

res = {"cases": n,
       "0xA37C": "tail provider+72(gp+172, 0, 5)",
       "0xA2EA": "tail 0xA204(1)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
