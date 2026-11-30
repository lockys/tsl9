import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
SVCCTRL = 0x1264e; ARMMSG2 = 0x136d0; SETFLAG = 0x13ba6; SELECTOR = 0x12aa0
FB50, FB3A = 0x14b50, 0x14b3a
F7E4, F7C6, F7AE = 0x147e4, 0x147c6, 0x147ae
FRAMEP = 0x20060000
FAR = {FB50: "b50", FB3A: "b3a", F7E4: "7e4", F7C6: "7c6", F7AE: "7ae"}
STOPS = {SVCCTRL, ARMMSG2, SETFLAG, SELECTOR, DONE} | set(FAR)


def drive(entry, opcode, ident, frame0, val):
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
        if pc in FAR:
            events.append(("far", FAR[pc])); return events
        if pc == SVCCTRL:
            events.append(("svcctrl", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == ARMMSG2:
            events.append(("armmsg2", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SETFLAG:
            events.append(("setflag", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SELECTOR:
            events.append(("selector", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]


random.seed(186192)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 32)
    frame0 = random.choice([0, 1, 2, random.randrange(256)])
    val = 1 if random.random() < 0.7 else random.choice([0, 2, 5])

    # opcode 186 (enter at 0x14446 with a1=186)
    ev = drive(0x14446, 186, ident, frame0, val)
    if val != 1:
        exp = [("far", "b50")]
    elif frame0 == 1:
        exp = [("far", "b3a")]
    elif frame0 == 2:
        exp = [("svcctrl", 1, 0), ("armmsg2", ident), ("done",)]
    else:
        exp = [("done",)]
    assert ev == exp, ("186", frame0, val, ev, exp)

    # opcode 192 (enter at 0x1447a with a1=192)
    ev = drive(0x1447a, 192, ident, frame0, val)
    if val != 1:
        exp = [("far", "7e4")]
    elif frame0 == 1:
        exp = [("far", "7c6")]
    elif frame0 == 0:
        exp = [("far", "7ae")]
    elif frame0 == 2:
        exp = [("setflag", ident, 2), ("selector", 0), ("selector", 1), ("selector", 2), ("done",)]
    else:
        exp = [("done",)]
    assert ev == exp, ("192", frame0, val, ev, exp)
    n += 1
res = {"cases": n * 2, "op186": "val1, frame[0] 1/2", "op192": "val1, frame[0] 0/1/2"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
