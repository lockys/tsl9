import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BEFC = 0x2000BEFC
BEFD = 0x2000BEFD
GP240 = GP + 240; GP241 = GP + 241
A_E220 = 0xe220


def call_simple(entry, a0, mem):
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": a0}, mem, stops={DONE}, limit=200)
    assert pc == DONE
    return r["a0"] & M


random.seed(0xd53c)
n = 0
# --- getters/setter ---
for _ in range(5000):
    v = random.randrange(256)
    assert call_simple(0xbcec, 0, {BEFC & M: v}) == v
    v2 = random.randrange(256)
    assert call_simple(0xbcf6, 0, {BEFD & M: v2}) == v2
    v3 = random.randrange(1 << 16)
    mem = {}
    call_simple(0xbd00, v3, mem)
    assert mem.get(BEFD & M, None) == (v3 & 0xff)
    n += 3

# --- 0xD53C ---
for _ in range(20000):
    g240 = random.choice([0, random.randrange(1, 256)])
    s = random.choice([0, random.randrange(1, 256)])
    mem = {BEFC & M: s, GP240 & M: g240, GP241 & M: random.randrange(256)}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {A_E220, DONE}
    pc = 0xd53c
    pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
    if g240 != 0 and s != 0:
        assert pc == A_E220
        assert (regs["a0"] & M, regs["a1"] & M, regs["a2"] & M) == (76, 1, 0)
        assert mem.get(GP241 & M) == 1
    elif g240 == 0 and s == 0:
        assert pc == A_E220
        assert (regs["a0"] & M, regs["a1"] & M, regs["a2"] & M) == (77, 1, 0)
        assert mem.get(GP241 & M) == 0
    else:
        assert pc == DONE
    n += 1

res = {"cases": n,
       "0xBCEC": "(uint8)[0x2000BEFC]", "0xBCF6": "(uint8)[0x2000BEFD]", "0xBD00": "[0x2000BEFD]=v",
       "0xD53C": "s=0xBCEC(); if gp[240] && s: gp[241]=1, tail 0xE220(76,1,0); "
                 "if !gp[240] && !s: gp[241]=0, tail 0xE220(77,1,0); else ret"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
