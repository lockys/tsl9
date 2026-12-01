import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
SLOT72 = 0x40000 + 72; STUB = 0xBEE0
SEL = 0x9792; DEFER = 0x13d48
BUF = 0x2000BF48
B5C = 0x2000BF5C; B5D = 0x2000BF5D; B5E = 0x2000BF5E; B5F = 0x2000BF5F


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


random.seed(0xd272)
n = 0

# ---- 0xD272 ----
for _ in range(3000):
    mem = {}; wr(mem, SLOT72, STUB)
    pc, r, _ = run(0xd272, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE, STUB}, limit=400)
    assert pc == STUB and (r["a0"] & M) == BUF and (r["a1"] & M) == 0 and (r["a2"] & M) == 19
    n += 1

# ---- 0xD2EE(on) ----
for _ in range(10000):
    on = random.randrange(256); hi = random.randrange(256)
    mem = {B5D & M: hi}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": on}
    stops = {DONE, SEL, DEFER}
    pc, r, _ = run(0xd2ee, regs, mem, stops=stops, limit=1000)
    assert pc == SEL, pc
    hw = on | (hi << 8)
    assert (r["a0"] & M) == (1 if hw != 0 else 0), (on, hi, r["a0"])
    assert mem.get(B5C & M) == on
    r["a0"] = 0
    pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=1000)
    assert pc == DEFER and (r["a0"] & M) == 0, (pc, r["a0"])
    n += 1

# ---- 0xD314 / 0xD322 ----
for entry, shift in ((0xd314, 0), (0xd322, 1)):
    for _ in range(6000):
        hw = random.randrange(1 << 16)
        mem = {B5C & M: hw & 0xff, B5D & M: (hw >> 8) & 0xff}
        pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=200)
        assert pc == DONE and (r["a0"] & M) == ((1 if hw != 0 else 0) << shift), (hw, r["a0"])
        n += 1

# ---- 0xD3C6(on) ----
for _ in range(8000):
    on = random.randrange(256)
    mem = {B5E & M: random.randrange(256)}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": on}
    stops = {DONE, SEL}
    pc, r, _ = run(0xd3c6, regs, mem, stops=stops, limit=1000)
    assert pc == SEL and (r["a0"] & M) == on, (pc, r["a0"], on)
    r["a0"] = 0
    pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=1000)
    assert pc == DONE, pc
    assert mem.get(B5E & M) == (2 if on == 0 else 1), (on, mem.get(B5E & M))
    n += 1

# ---- 0xD3E8 ----
for _ in range(4000):
    v = random.randrange(256)
    pc, r, _ = run(0xd3e8, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {B5F & M: v}, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == (1 if v != 0 else 0)
    n += 1

res = {"cases": n,
       "0xD272": "tail provider[+72](0x2000BF48, 0, 19)",
       "0xD2EE": "[0x2000BF5C].b=on; p9792(u16[0x2000BF5C]!=0); tail 0x13D48(0)",
       "0xD314": "return u16[0x2000BF5C]!=0",
       "0xD322": "return (u16[0x2000BF5C]!=0)<<1",
       "0xD3C6": "p9792(on); [0x2000BF5E]=(on==0?2:1)",
       "0xD3E8": "return [0x2000BF5F]!=0"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
