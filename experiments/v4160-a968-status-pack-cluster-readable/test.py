import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BED1 = 0x2000BED1
BED6 = 0x2000BED6; BED7 = 0x2000BED7
BED8 = 0x2000BED8; BED9 = 0x2000BED9; BEDA = 0x2000BEDA; BEDB = 0x2000BEDB

random.seed(0xa968)
n = 0

# --- 0xA968: presence flag ---
for _ in range(5000):
    v = random.randrange(256)
    pc, r, _ = run(0xa968, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {BED1 & M: v}, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == (1 if v != 0 else 0), (v, r["a0"])
    n += 1

# --- 0xA976: 4-byte status packer ---
for _ in range(30000):
    f0 = random.randrange(256); f1 = random.randrange(256)
    f2 = random.randrange(256); f3 = random.randrange(256)
    mem = {BED8 & M: f0, BED9 & M: f1, BEDA & M: f2, BEDB & M: f3}
    pc, r, _ = run(0xa976, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=300)
    assert pc == DONE
    exp = 1 if (1 <= f1 <= 2) else 0
    exp |= (f0 << 1)
    exp |= (f2 << 3)
    exp |= 4 if f0 != 0 else (f3 << 2)
    exp &= 0xFF
    assert (r["a0"] & M) == exp, (f0, f1, f2, f3, hex(r["a0"]), hex(exp))
    n += 1

# --- 0xA9BC: two-field classifier ---
for _ in range(10000):
    a = random.randrange(256); b = random.randrange(256)
    mem = {BED6 & M: a, BED7 & M: b}
    pc, r, _ = run(0xa9bc, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=200)
    assert pc == DONE
    exp = (1 if a == 2 else 0) | (2 if b == 2 else 0)
    assert (r["a0"] & M) == exp, (a, b, r["a0"], exp)
    n += 1

res = {"cases": n,
       "0xA968": "([0x2000BED1] != 0)",
       "0xA976": "r=(f1 in {1,2}); r|=f0<<1; r|=f2<<3; r|=(f0?4:f3<<2); r&0xFF "
                 "(f0..f3 = [0x2000BED8..BEDB])",
       "0xA9BC": "([0x2000BED6]==2 ?1:0) | ([0x2000BED7]==2 ?2:0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
