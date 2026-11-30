import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
VALIDATE = 0x92f2; EVENTDISP = 0x126a0; SETFLAG = 0x13ba6; REFRESH = 0x13c4e
FAR740 = 0x14740
FRAMEP = 0x20060000
STOPS = {VALIDATE, EVENTDISP, SETFLAG, REFRESH, FAR740, DONE}


def drive(entry, opcode, ident, frame0, val, validate_ret):
    mem = {}
    mem[FRAMEP] = frame0
    for i in range(4):
        mem[SP + 188 + i] = (DONE >> (8 * i)) & 0xff
    events = []
    pc = entry
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a1": opcode, "s0": FRAMEP, "s1": ident, "s2": val}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=800)
        if pc == DONE:
            events.append(("done",)); return events
        if pc == FAR740:
            events.append(("far740",)); return events
        if pc == VALIDATE:
            events.append(("validate", r["a0"], r["a1"])); regs = dict(r, a0=validate_ret); pc = r["ra"]
        elif pc == EVENTDISP:
            events.append(("eventdisp", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SETFLAG:
            events.append(("setflag", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == REFRESH:
            events.append(("refresh",)); regs = dict(r, a0=0); pc = r["ra"]


random.seed(240176)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 32)
    frame0 = random.choice([0, 1, 2, random.randrange(256)])

    # opcode 240 (enter at 0x144c2 with a1=240)
    val = random.randrange(0, 40)
    validate_ret = 0 if random.random() < 0.5 else random.randrange(1, 1 << 32)
    ev = drive(0x144c2, 240, ident, frame0, val, validate_ret)
    if val <= 13:
        exp = [("done",)]
    elif validate_ret != 0:
        exp = [("validate", FRAMEP, 14), ("done",)]
    else:
        exp = [("validate", FRAMEP, 14), ("eventdisp", ident, FRAMEP + 14, (val - 14) & 0xffff), ("done",)]
    assert ev == exp, ("240", val, validate_ret, ev, exp)

    # opcode 176 (enter at 0x144f8)
    ev = drive(0x144f8, 176, ident, frame0, 1, 0)
    if frame0 == 1:
        exp = [("setflag", ident, 1), ("refresh",), ("done",)]
    else:
        exp = [("far740",)]
    assert ev == exp, ("176", frame0, ev, exp)
    n += 1
res = {"cases": n * 2, "op240": "val>13 -> validate -> 0x126A0", "op176": "frame[0]==1 -> setflag+0x13C4E"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
