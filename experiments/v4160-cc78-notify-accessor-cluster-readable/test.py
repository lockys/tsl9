import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BF25 = 0x2000BF25
BF29 = 0x2000BF29
AC7AA = 0xc7aa; A9792 = 0x9792; A13D48 = 0x13d48


random.seed(0xcc78)
n = 0
# --- 0xCC78 / 0xCC82 ---
for _ in range(5000):
    v = random.randrange(1 << 16)
    mem = {}
    pc, r, _ = run(0xcc78, {"sp": SP, "gp": GP, "ra": DONE, "a0": v}, mem, stops={DONE}, limit=200)
    assert pc == DONE and mem.get(BF25 & M) == (v & 0xff)
    v2 = random.randrange(256)
    pc, r, _ = run(0xcc82, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {BF25 & M: v2}, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == v2
    n += 2

# --- 0xCC8C ---
for _ in range(20000):
    a0 = random.choice([0, 1, random.randrange(256)])
    a1 = random.choice([0, 1, random.randrange(256)])
    mem = {BF25 & M: random.randrange(256), BF29 & M: random.randrange(256)}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": a0, "a1": a1}
    stops = {AC7AA, A9792, A13D48, DONE}
    pc = 0xcc8c
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 15
        if pc == DONE:
            events.append(("ret",)); break
        if pc == AC7AA:
            events.append("c7aa"); regs["a0"] = 0; pc = regs["ra"]
        elif pc == A9792:
            events.append(("9792", regs["a0"] & M)); regs["a0"] = 0; pc = regs["ra"]
        elif pc == A13D48:
            events.append(("13d48", regs["a0"] & M)); break
        else:
            raise AssertionError(hex(pc))
    exp = ["c7aa"]
    if a1 != 0:
        exp.append(("9792", a0 & M))
    exp.append(("13d48", 0))
    assert events == exp, (a0, a1, events, exp)
    assert mem.get(BF29 & M) == 0
    if a0 == 0:
        assert mem.get(BF25 & M) == 0
    n += 1

res = {"cases": n,
       "0xCC78": "[0x2000BF25]=v", "0xCC82": "(uint8)[0x2000BF25]",
       "0xCC8C": "[0x2000BF29]=0; c7aa(); if a0==0 [0x2000BF25]=0; if a1 9792(a0); tail 13d48(0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
