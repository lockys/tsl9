import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
SLOT124 = 0x40000 + 124; STUB = 0xBEE0
CONN = 0x2000CE00
GP193 = GP + 193; BFB4 = 0x2000BFB4


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def run_prov(entry, V):
    mem = {}; wr(mem, SLOT124, STUB)
    stops = {DONE, STUB}
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops=stops, limit=2000)
    assert pc == STUB
    r["a0"] = V
    pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=2000)
    assert pc == DONE, pc
    return r["a0"] & M


random.seed(0x81b0)
n = 0

# 0x81B0 / 0x81CA
for _ in range(8000):
    V = random.randrange(1 << 16)
    assert run_prov(0x81b0, V) == ((V * 10) >> 4)
    n += 1
for _ in range(8000):
    V = random.randrange(1 << 16)
    assert run_prov(0x81ca, V) == ((((V * 10) >> 4) * 1000) & M)
    n += 1

# 0x81DE: (conn[5]&3)+1
for _ in range(6000):
    c5 = random.randrange(256)
    mem = {}; wr(mem, GP + 84, CONN); mem[(CONN + 5) & M] = c5
    pc, r, _ = run(0x81de, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == ((c5 & 3) + 1)
    n += 1

# 0x820C(idx): if idx<=2 [gp+193+idx]=0
for _ in range(6000):
    idx = random.randrange(8); seed = random.randrange(1, 256)
    mem = {(GP193 + (idx if idx < 4 else 0)) & M: seed}
    mem[(GP193 + idx) & M] = seed
    pc, r, _ = run(0x820c, {"sp": SP, "gp": GP, "ra": DONE, "a0": idx}, mem, stops={DONE}, limit=200)
    assert pc == DONE
    if idx <= 2:
        assert mem.get((GP193 + idx) & M) == 0
    else:
        assert mem.get((GP193 + idx) & M) == seed
    n += 1

# 0x821E(idx): conn[4]&8 ->0; idx>2 ->0; else [gp+193+idx]<3
for _ in range(10000):
    idx = random.randrange(8); c4 = random.randrange(256); slot = random.randrange(256)
    mem = {}; wr(mem, GP + 84, CONN); mem[(CONN + 4) & M] = c4
    mem[(GP193 + idx) & M] = slot
    pc, r, _ = run(0x821e, {"sp": SP, "gp": GP, "ra": DONE, "a0": idx}, mem, stops={DONE}, limit=300)
    assert pc == DONE
    if c4 & 8:
        exp = 0
    elif idx > 2:
        exp = 0
    else:
        exp = 1 if slot < 3 else 0
    assert (r["a0"] & M) == exp, (idx, c4, slot, r["a0"], exp)
    n += 1

# 0x828C: [0x2000BFB4] >= 4
for _ in range(4000):
    v = random.randrange(256)
    pc, r, _ = run(0x828c, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {BFB4 & M: v}, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == (1 if v >= 4 else 0)
    n += 1

res = {"cases": n,
       "0x81B0": "(provider[+124]()*10)>>4",
       "0x81CA": "0x81B0()*1000",
       "0x81DE": "(conn[5]&3)+1",
       "0x820C": "if idx<=2 [gp+193+idx]=0",
       "0x821E": "conn[4]&8?0: idx>2?0: ([gp+193+idx]<3)",
       "0x828C": "[0x2000BFB4]>=4"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
