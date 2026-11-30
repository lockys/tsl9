import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
A17344 = 0x17344; AA664 = 0xa664; AA6AA = 0xa6aa; A163AC = 0x163ac
AB6F4 = 0xb6f4; SENDBYTE = 0x13f66; VALIDATE = 0x92f2; RESET = 0x1400c
FRAMEP = 0x20060000
STOPS = {A17344, AA664, AA6AA, A163AC, AB6F4, SENDBYTE, VALIDATE, RESET, DONE}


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
        if pc == A17344:
            events.append(("a17344", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == AA664:
            events.append(("a664",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == AA6AA:
            events.append(("a6aa",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == A163AC:
            events.append(("a163ac", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == AB6F4:
            events.append(("b6f4", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SENDBYTE:
            events.append(("sendbyte", r["a0"], r["a1"], r["a2"])); return events
        elif pc == VALIDATE:
            events.append(("validate", r["a0"], r["a1"])); regs = dict(r, a0=validate_ret); pc = r["ra"]
        elif pc == RESET:
            events.append(("reset", r["a0"], r["a1"])); return events


random.seed(161164)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 32)
    frame0 = random.choice([0, 1, 2, 5, 6, random.randrange(256)])
    val = random.randrange(256)
    vret = 0 if random.random() < 0.5 else random.randrange(1, 1 << 32)

    # 161
    ev = drive(0x149c2, 161, ident, frame0, val, vret)
    assert ev == [("a17344", 1 if frame0 != 0 else 0, 1), ("done",)], ("161", ev)
    # 166
    ev = drive(0x149d4, 166, ident, frame0, val, vret)
    assert ev == [("a664",) if frame0 != 0 else ("a6aa",), ("done",)], ("166", ev)
    # 167
    ev = drive(0x149ea, 167, ident, frame0, val, vret)
    assert ev == [("a163ac", ident, 167, frame0), ("done",)], ("167", ev)
    # 162
    ev = drive(0x149fc, 162, ident, frame0, val, vret)
    exp = []
    if 1 <= frame0 <= 5:
        exp.append(("b6f4", frame0))
    exp.append(("sendbyte", ident, 162, frame0))
    assert ev == exp, ("162", frame0, ev, exp)
    # 164
    ev = drive(0x14a40, 164, ident, frame0, val, vret)
    if vret == 0:
        assert ev == [("validate", FRAMEP, val & 0xff), ("reset", ident, 164)], ("164", ev)
    else:
        assert ev == [("validate", FRAMEP, val & 0xff), ("done",)], ("164", ev)
    n += 1
res = {"cases": n * 5, "ops": [161, 166, 167, 162, 164]}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
