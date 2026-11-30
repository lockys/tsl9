import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
SETFLAG = 0x13ba6; A820C = 0x820c; A1074C = 0x1074c; A12A6E = 0x12a6e
STOPS = {SETFLAG, A820C, A1074C, A12A6E, DONE}


def drive(entry, ident):
    mem = {}
    for i in range(4):
        mem[SP + 188 + i] = (DONE >> (8 * i)) & 0xff
    ev = []
    pc = entry
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a1": 192, "s0": 0x20060000, "s1": ident, "s2": 1}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return ev + [("done",)]
        if pc == SETFLAG:
            ev.append(("setflag", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == A820C:
            ev.append(("820c", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == A1074C:
            ev.append(("1074c", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == A12A6E:
            ev.append(("12a6e", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]


random.seed(1920)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 32)
    ev = drive(0x147ae, ident)
    assert ev == [("setflag", ident, 0), ("820c", 0), ("1074c", 0), ("done",)], ("f0", ev)
    ev = drive(0x147c6, ident)
    assert ev == [("setflag", ident, 2), ("12a6e", 0), ("12a6e", 1), ("12a6e", 2), ("done",)], ("f1", ev)
    n += 1
res = {"cases": n * 2, "f0": "setflag0+820c+1074c", "f1": "setflag2+12a6e(0,1,2)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
