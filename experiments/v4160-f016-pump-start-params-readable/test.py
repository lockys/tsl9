import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BF8C = 0x2000BF8C
BE8D = 0x2000BF8D
BE8E = 0x2000BF8E
BF11 = 0x2000BF11
AEE9A = 0xee9a; A9124 = 0x9124
CB_EEE0 = 0xeee0


random.seed(0xf016)
n = 0
# --- 0xEF6C ---
for _ in range(5000):
    v = random.randrange(256)
    pc, r, _ = run(0xef6c, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {BF8C & M: v}, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == v
    n += 1

# --- 0xF016 ---
for _ in range(20000):
    p0 = random.randrange(1 << 16); p1 = random.randrange(1 << 16)
    mem = {BF11 & M: 0xAB}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": p0, "a1": p1}
    stops = {AEE9A, A9124, DONE}
    pc = 0xf016
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 15
        if pc == DONE:
            term = ("ret",); break
        if pc == AEE9A:
            events.append("stop"); regs["a0"] = 0; pc = regs["ra"]
        elif pc == A9124:
            term = ("sched", regs["a0"] & M, regs["a1"] & M, regs["a2"] & M, regs["a3"] & M); break
        else:
            raise AssertionError(hex(pc))
    assert events == ["stop"]
    assert term == ("sched", CB_EEE0, 0, 20, 0), term
    assert mem.get(BE8D & M) == (p1 & 0xff)
    assert mem.get(BE8E & M) == (p0 & 0xff)
    assert mem.get(BF11 & M) == 1
    n += 1

res = {"cases": n,
       "0xEF6C": "(uint8)[0x2000BF8C]",
       "0xF016": "[0x2000BF8D]=p1; stop_ee9a(); [0x2000BF8E]=p0; [0x2000BF11]=1; "
                 "tail scheduler_add(0xEEE0, 0, 20, 0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
