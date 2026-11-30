import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
SETFLAG = 0x13ba6; SELECTOR = 0x12ad0
CASE2, CASE3, CASE4 = 0x1454a, 0x1473e, 0x14748
FRAMEP = 0x20060000
CASES = {CASE2: "case2", CASE3: "case3", CASE4: "case4"}
STOPS = {SETFLAG, SELECTOR, DONE} | set(CASES)


TBL = 0x1a6a4
TBL_WORDS = [0xffff9e8a, 0xffff9e9a, 0xffff9ea6, 0xffffa09a, 0xffffa0a4]


def drive(ident, frame0):
    mem = {}
    for k, w in enumerate(TBL_WORDS):
        for j in range(4):
            mem[TBL + k * 4 + j] = (w >> (8 * j)) & 0xff
    mem[FRAMEP] = frame0
    for i in range(4):
        mem[SP + 188 + i] = (DONE >> (8 * i)) & 0xff
    events = []
    pc = 0x14512
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a1": 208, "s0": FRAMEP, "s1": ident, "s2": 1}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=800)
        if pc == DONE:
            events.append(("done",)); return events
        if pc in CASES:
            events.append((CASES[pc],)); return events
        if pc == SETFLAG:
            events.append(("setflag", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SELECTOR:
            events.append(("selector", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]


random.seed(208208)
n = 0
for _ in range(80):
    for frame0 in range(256):
        ident = random.randrange(1 << 32)
        ev = drive(ident, frame0)
        if frame0 == 0:
            exp = [("setflag", ident, 0), ("selector", 0), ("done",)]
        elif frame0 == 1:
            exp = [("setflag", ident, 3), ("selector", 2), ("done",)]
        elif frame0 == 2:
            exp = [("case2",)]
        elif frame0 == 3:
            exp = [("case3",)]
        elif frame0 == 4:
            exp = [("case4",)]
        else:
            exp = [("done",)]
        assert ev == exp, (frame0, ev, exp)
        n += 1
res = {"cases": n, "jumptable": {"0": "setflag0+sel0", "1": "setflag3+sel2",
       "2": "0x1454A", "3": "0x1473E", "4": "0x14748", ">4": "none"}}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
