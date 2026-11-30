import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C234 = 0x2000C234
BF01 = 0x2000BF01
A9124 = 0x9124
CB_B6BC = 0xb6bc

n = 0
# --- 0xB6A8 : exhaustive over all 256 byte values ---
for b in range(256):
    mem = {C234 & M: b}
    pc, r, _ = run(0xb6a8, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=200)
    assert pc == DONE
    exp = 1 if (b & 0x30) == 0x20 else 0
    assert (r["a0"] & M) == exp, (b, r["a0"], exp)
    n += 1

# --- 0xB6BC : poll + conditional self-reschedule ---
for b in range(256):
    mem = {C234 & M: b, BF01 & M: 0xAB}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    pc, regs, _ = run(0xb6bc, regs, mem, stops={A9124, DONE}, limit=500)
    r = 1 if (b & 0x30) == 0x20 else 0
    assert mem.get(BF01 & M) == r, (b, mem.get(BF01 & M), r)
    if r != 0:
        assert pc == A9124
        assert regs["a0"] & M == CB_B6BC and regs["a1"] & M == 0
        assert regs["a2"] & M == 100 and regs["a3"] & M == 0
    else:
        assert pc == DONE
    n += 1

res = {"cases": n,
       "0xB6A8": "((uint8)[0x2000C234] & 0x30) == 0x20 ? 1 : 0",
       "0xB6BC": "r=0xB6A8(); [0x2000BF01]=r; if r tail scheduler_add(0xB6BC, 0, 100, 0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
