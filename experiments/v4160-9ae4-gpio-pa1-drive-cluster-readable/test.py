import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
CANCEL = 0x90b0; CB = 0x9ad2
ODR = 0x4001080C; BSRR = 0x40010810; BRR = 0x40010814
GP168 = GP + 168


def rd(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4))


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


random.seed(0x9ae4)
n = 0

# --- 0x9AE4: BRR = 2 ---
for _ in range(2000):
    mem = {}
    pc, r, _ = run(0x9ae4, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=200)
    assert pc == DONE and rd(mem, BRR) == 2
    n += 1

# --- 0x9AF0: if [gp+168]==0 BSRR=2 ---
for _ in range(4000):
    flag = random.randrange(256)
    mem = {GP168 & M: flag}
    pc, r, _ = run(0x9af0, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=200)
    assert pc == DONE
    assert rd(mem, BSRR) == (2 if flag == 0 else 0)
    n += 1

# --- 0x9B36: if [gp+168]==0 ODR ^= 2 ---
for _ in range(4000):
    flag = random.randrange(256); odr0 = random.randrange(1 << 32)
    mem = {GP168 & M: flag}; wr(mem, ODR, odr0)
    pc, r, _ = run(0x9b36, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=200)
    assert pc == DONE
    assert rd(mem, ODR) == (odr0 ^ 2 if flag == 0 else odr0)
    n += 1

# --- 0x9B02(on): cancel(&0x9AD2); [gp+168]=on; on? BRR=2 : (tail 0x9AF0 -> BSRR=2) ---
for _ in range(8000):
    on = random.randrange(256)
    mem = {GP168 & M: random.randrange(256)}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": on}
    stops = {DONE, CANCEL}
    pc, r, _ = run(0x9b02, regs, mem, stops=stops, limit=2000)
    assert pc == CANCEL and (r["a0"] & M) == CB, (pc, r["a0"])
    r["a0"] = 0
    pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=2000)
    assert pc == DONE, pc
    assert mem.get(GP168 & M) == (on & 0xff)
    if on != 0:
        assert rd(mem, BRR) == 2 and rd(mem, BSRR) == 0
    else:
        # fell through to 0x9AF0 with [gp+168]==0 -> BSRR=2
        assert rd(mem, BSRR) == 2 and rd(mem, BRR) == 0
    n += 1

res = {"cases": n,
       "regs": "GPIOA @0x40010800: ODR+0x0C, BSRR+0x10, BRR+0x14; flag [gp+168]",
       "0x9AE4": "BRR=2 (clear PA1)",
       "0x9AF0": "if [gp+168]==0: BSRR=2 (set PA1)",
       "0x9B02": "cancel(&0x9AD2); [gp+168]=on; on? BRR=2 : tail 0x9AF0 (set PA1)",
       "0x9B36": "if [gp+168]==0: ODR^=2 (toggle PA1)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
