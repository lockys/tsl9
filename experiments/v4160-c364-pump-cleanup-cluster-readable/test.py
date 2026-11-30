import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BF0E = 0x2000BF0E; BF10 = 0x2000BF10; BF12 = 0x2000BF12; BF13 = 0x2000BF13
AEF76 = 0xef76; ABD6E = 0xbd6e; A9454 = 0x9454


random.seed(0xc364)
n = 0
# --- 0xC35A ---
for _ in range(5000):
    v = random.randrange(256)
    pc, r, _ = run(0xc35a, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {BF12 & M: v}, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == v
    n += 1

# --- 0xC364 ---
for _ in range(20000):
    bf10 = random.choice([0, random.randrange(1, 256)])
    bf12 = random.choice([0, random.randrange(1, 256)])
    bf13 = random.choice([0, random.randrange(1, 256)])
    mem = {BF10 & M: bf10, BF12 & M: bf12, BF13 & M: bf13}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {AEF76, ABD6E, DONE}
    pc = 0xc364
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 15
        if pc == DONE:
            break
        if pc == AEF76:
            events.append(("ef76", regs["a0"] & M)); regs["a0"] = 0; pc = regs["ra"]
        elif pc == ABD6E:
            events.append(("bd6e", regs["a0"] & M)); regs["a0"] = 0; pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))
    exp = []
    if bf10 != 0:
        exp.append(("ef76", 0))
    if bf12 != 0:
        exp.append(("bd6e", 0))
    assert events == exp, (bf10, bf12, bf13, events, exp)
    assert mem.get(BF13 & M) == (0 if bf13 != 0 else bf13)
    n += 1

# --- 0xC3AC ---
for _ in range(5000):
    mem = {}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    pc, regs, _ = run(0xc3ac, regs, mem, stops={A9454, DONE}, limit=300)
    assert pc == A9454, hex(pc)   # tail
    assert regs["a0"] & M == 1
    assert mem.get(BF0E & M) == 50
    n += 1

res = {"cases": n,
       "0xC35A": "(uint8)[0x2000BF12]",
       "0xC364": "if [0x2000BF10] ef76(0); if [0x2000BF12] bd6e(0); if [0x2000BF13] [0x2000BF13]=0",
       "0xC3AC": "[0x2000BF0E]=50; tail 0x9454(1)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
