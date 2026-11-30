import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C9124 = 0x9124; C106C0 = 0x106c0
SCHED = 0x106E0   # auipc(0x108a8) - 456
PTR = 0x20006800
STOPS = {C9124, C106C0, DONE}


def drive(typ, b4):
    mem = {PTR + 3: typ & 0xff, PTR + 4: b4 & 0xff}
    ev = []
    pc, regs = 0x10870, {"sp": SP, "gp": GP, "ra": DONE, "a0": PTR}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ("ret",), ev
        if pc == C9124:
            ev.append(("9124", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C106C0:
            ev.append(("106c0", r["a0"])); return ("tail106c0",), ev


def model(typ, b4):
    t = typ & 0xff
    if t & 16:
        code, sched = 83, True
    elif t & 4:
        code, sched = 84, True
    elif t & 64:
        code, sched = 85, True
    elif t & 1:
        code, sched = 86, True
    elif b4 & 1:
        code, sched = 87, True
    else:
        code, sched = 82, False
    ev = []
    if sched:
        ev.append(("9124", SCHED, 0, 600, 0))
    ev.append(("106c0", code))
    return ("tail106c0",), ev


random.seed(0x10874 & 0xffff)
n = 0
for _ in range(20000):
    typ = random.randrange(256)
    b4 = random.randrange(256)
    ge, gev = drive(typ, b4)
    ee, eev = model(typ, b4)
    assert ge == ee and gev == eev, (typ, b4, gev, eev)
    n += 1

res = {"cases": n,
       "dispatch": "typ[3] bit16->83, bit4->84, bit64->85, bit1->86, else b4&1->87 else 82",
       "sched": "all but 82: 0x9124(0x106E0,0,600,0); then tailcall 0x106C0(code)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
