import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BEDC = 0x2000BEDC
C272 = 0x2000C272


def wh(mem, a, v):
    mem[a & M] = v & 0xff; mem[(a + 1) & M] = (v >> 8) & 0xff


random.seed(0xa9de)
n = 0
# --- 0xA9DE ---
for _ in range(5000):
    v = random.randrange(256)
    pc, r, _ = run(0xa9de, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {BEDC & M: v}, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == v
    n += 1

# --- 0xA9E8 ---
for _ in range(30000):
    hw = random.randrange(1 << 16)
    mem = {}; wh(mem, C272, hw)
    pc, r, _ = run(0xa9e8, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=300)
    assert pc == DONE
    lo = (hw >> 4) & 3; hi = (hw >> 12) & 3
    if lo == 1 or hi == 1:
        exp = 1
    elif lo == 2 or hi == 2:
        exp = 2
    else:
        exp = 0
    assert (r["a0"] & M) == exp, (hex(hw), r["a0"], exp)
    n += 1

res = {"cases": n,
       "0xA9DE": "(uint8)[0x2000BEDC]",
       "0xA9E8": "hw=[0x2000C272]; lo=(hw>>4)&3; hi=(hw>>12)&3; "
                 "lo==1||hi==1 ->1; lo==2||hi==2 ->2; else 0"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
