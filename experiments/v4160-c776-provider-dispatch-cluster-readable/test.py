import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
PROV = 0x40000
SLOT72 = PROV + 72; SLOT76 = PROV + 76
STUB_W = 0xBEE0; STUB_R = 0xBEE2
C6A8 = 0xc6a8
GP220 = GP + 220           # 0x200040DC
BF18 = 0x2000BF18
TAIL_PTR = 0x2000C290


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


random.seed(0xc776)
n = 0

# ---------------- 0xC776 ----------------
for _ in range(8000):
    value = random.randrange(256)
    mem = {}
    wr(mem, SLOT76, STUB_W)
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": value}
    stops = {DONE, STUB_W, C6A8}
    pc, r, _ = run(0xc776, regs, mem, stops=stops, limit=2000)
    assert pc == STUB_W, pc
    assert (r["a0"] & M) == GP220 and (r["a1"] & M) == value and (r["a2"] & M) == 7, (r["a0"], r["a1"], r["a2"])
    r["a0"] = 0
    pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=2000)
    assert pc == C6A8 and (r["a0"] & M) == TAIL_PTR, (pc, r["a0"])
    n += 1

# ---------------- 0xC798 ----------------
for _ in range(8000):
    mem = {}
    wr(mem, SLOT72, STUB_R)
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {DONE, STUB_R}
    pc, r, _ = run(0xc798, regs, mem, stops=stops, limit=2000)
    assert pc == STUB_R, pc
    assert (r["a0"] & M) == GP220 and (r["a1"] & M) == 0 and (r["a2"] & M) == 7, (r["a0"], r["a1"], r["a2"])
    n += 1

# ---------------- 0xC462 ----------------
for _ in range(4000):
    v = random.randrange(256)
    pc, r, _ = run(0xc462, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {BF18 & M: v}, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == (1 if v == 1 else 0), (v, r["a0"])
    n += 1

res = {"cases": n,
       "0xC776": "provider[+76](gp+220, value, 7); tail 0xC6A8(0x2000C290)",
       "0xC798": "tail provider[+72](gp+220, 0, 7)",
       "0xC462": "return ([0x2000BF18] == 1)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
