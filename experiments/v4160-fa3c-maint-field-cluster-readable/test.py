import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP276 = GP + 276; GP277 = GP + 277; GP278 = GP + 278; GP281 = GP + 281
CONN = 0x20005000
P72 = 0x40000 + 72; S72 = 0xC0072
AFD6A = 0xfd6a


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


random.seed(0xfa3c)
n = 0
# --- 0xFA3C : gp[277]=gp[276] ---
for _ in range(5000):
    c = random.randrange(256); p = random.randrange(256)
    mem = {GP276 & M: c, GP277 & M: p}
    pc, r, _ = run(0xfa3c, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=200)
    assert pc == DONE and mem.get(GP277 & M) == c and mem.get(GP276 & M) == c
    n += 1

# --- 0xFA4A : (u16)gp[278]=0 ---
for _ in range(5000):
    mem = {GP278 & M: 0xAA, (GP278 + 1) & M: 0xBB}
    pc, r, _ = run(0xfa4a, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=200)
    assert pc == DONE and mem.get(GP278 & M) == 0 and mem.get((GP278 + 1) & M) == 0
    n += 1

# --- 0xFA50 : tail provider+72(gp+276, 0, 5) ---
for _ in range(5000):
    mem = {}; wr(mem, P72, S72)
    pc, regs, _ = run(0xfa50, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={S72, DONE}, limit=300)
    assert pc == S72 and regs["a0"] & M == GP276 and regs["a1"] & M == 0 and regs["a2"] & M == 5
    n += 1

# --- 0xFA62 : 3-bit field change -> fd6a ---
for _ in range(20000):
    conn4 = random.randrange(256)
    g281 = random.choice([0, 1, 7, random.randrange(256)])
    mem = {(CONN + 4) & M: conn4, GP281 & M: g281 & 0xff}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": CONN}
    pc, regs, _ = run(0xfa62, regs, mem, stops={AFD6A, DONE}, limit=300)
    f = (conn4 >> 1) & 7
    if (g281 & 0xff) == f:
        assert pc == DONE
        assert mem.get(GP281 & M) == (g281 & 0xff)
    else:
        assert pc == AFD6A, hex(pc)
        assert regs["a0"] & M == 0
        assert mem.get(GP281 & M) == f
    n += 1

res = {"cases": n,
       "0xFA3C": "gp[277]=gp[276]", "0xFA4A": "(u16)gp[278]=0",
       "0xFA50": "tail provider+72(gp+276, 0, 5)",
       "0xFA62": "f=(conn[4]>>1)&7; if gp[281]!=f: gp[281]=f, tail fd6a(0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
