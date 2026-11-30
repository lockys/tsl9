import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C1070A = 0x1070a; C129C4 = 0x129c4; C16DAC = 0x16dac; C128FE = 0x128fe; C16CC4 = 0x16cc4
STOPS = {C1070A, C129C4, C16DAC, C128FE, C16CC4, DONE}


def drive_12aa0(arg):
    ev = []
    mem = {}
    pc, regs = 0x12aa0, {"sp": SP, "gp": GP, "ra": DONE, "a0": arg}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, None
        if pc == C1070A:
            ev.append(("1070a",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C129C4:
            ev.append(("129c4", r["a0"])); return ev, "tail"
        elif pc == C16DAC:
            ev.append(("16dac", r["a0"])); return ev, "tail"


def drive_12abe(a0, a1, a2):
    pc, r, _ = run(0x12abe, {"sp": SP, "gp": GP, "ra": DONE, "a0": a0, "a1": a1, "a2": a2}, {}, stops=STOPS, limit=100)
    if pc == C128FE:
        return ("128fe", r["a0"], r["a1"])
    if pc == C16CC4:
        return ("16cc4", r["a0"], r["a1"], r["a2"], r["a3"])
    return ("?", hex(pc))


random.seed(0x12aa0 & 0xffff)
n = 0
for _ in range(20000):
    arg = random.choice([0, random.randrange(1, 1 << 32)])
    ev, _ = drive_12aa0(arg)
    if arg == 0:
        assert ev == [("1070a",), ("129c4", 0)], (arg, ev)
    else:
        assert ev == [("1070a",), ("16dac", arg)], (arg, ev)

    a0 = random.choice([0, random.randrange(1, 1 << 32)])
    a1 = random.randrange(1 << 32); a2 = random.randrange(1 << 32)
    r = drive_12abe(a0, a1, a2)
    if a0 == 0:
        assert r == ("128fe", a1, a2), (a0, a1, a2, r)
    else:
        assert r == ("16cc4", a0, a1, a2, 0), (a0, a1, a2, r)
    n += 1

res = {"cases": n,
       "0x12AA0": "0x1070A(); if arg==0 tail 0x129C4(0); else tail 0x16DAC(arg)",
       "0x12ABE": "if a0==0 tail 0x128FE(a1, a2); else tail 0x16CC4(a0, a1, a2, 0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
