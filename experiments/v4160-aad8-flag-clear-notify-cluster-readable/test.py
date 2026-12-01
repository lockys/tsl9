import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BEE2 = 0x2000BEE2; BEE4 = 0x2000BEE4; BEE6 = 0x2000BEE6
DISP = 0x167a6; LATCH = 0xb6f4

random.seed(0xaad8)
n = 0

# --- 0xAAD8: pure flag clear ---
for _ in range(3000):
    mem = {BEE2 & M: random.randrange(1, 256)}
    pc, r, _ = run(0xaad8, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=200)
    assert pc == DONE and mem.get(BEE2 & M) == 0
    n += 1

# --- 0xAAE2: clear [BEE6] then dispatch(156) ---
for _ in range(3000):
    mem = {BEE6 & M: random.randrange(1, 256)}
    pc, r, _ = run(0xaae2, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE, DISP}, limit=300)
    assert pc == DISP and (r["a0"] & M) == 156 and mem.get(BEE6 & M) == 0, (pc, r["a0"])
    n += 1

# --- 0xAAF2: clear [BEE4] then dispatch(154) ---
for _ in range(3000):
    mem = {BEE4 & M: random.randrange(1, 256)}
    pc, r, _ = run(0xaaf2, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE, DISP}, limit=300)
    assert pc == DISP and (r["a0"] & M) == 154 and mem.get(BEE4 & M) == 0, (pc, r["a0"])
    n += 1

# --- 0xAB02: latch command 13 ---
for _ in range(1000):
    pc, r, _ = run(0xab02, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {}, stops={DONE, LATCH}, limit=200)
    assert pc == LATCH and (r["a0"] & M) == 13, (pc, r["a0"])
    n += 1

res = {"cases": n,
       "0xAAD8": "[0x2000BEE2]=0",
       "0xAAE2": "[0x2000BEE6]=0; tail 0x167A6(156)",
       "0xAAF2": "[0x2000BEE4]=0; tail 0x167A6(154)",
       "0xAB02": "tail 0xB6F4(13)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
