import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
VALIDATE = 0x92f2; SCHED = 0x9124; SENDBYTE = 0x13f66
FINISH = 0x94ee; SENDBYTE189 = 0x13f7e
CB1, CB2 = 0x8e18, 0x99e8; FN950C = 0x9508
FRAMEP = 0x20060000
STOPS = {VALIDATE, SCHED, SENDBYTE, FINISH, SENDBYTE189, DONE}


def drive(entry, opcode, ident, val, validate_ret):
    mem = {}
    for i in range(4):
        mem[SP + 188 + i] = (DONE >> (8 * i)) & 0xff
    events = []
    pc = entry
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a1": opcode, "s0": FRAMEP, "s1": ident, "s2": val}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=800)
        if pc == DONE:
            events.append(("done",)); return events
        if pc == VALIDATE:
            events.append(("validate", r["a0"], r["a1"])); regs = dict(r, a0=validate_ret); pc = r["ra"]
        elif pc == SCHED:
            events.append(("sched", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=1); pc = r["ra"]
        elif pc == SENDBYTE:
            events.append(("sendbyte", r["a0"], r["a1"], r["a2"])); return events
        elif pc == FINISH:
            events.append(("finish", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SENDBYTE189:
            events.append(("sendbyte189", r["a0"], r["a1"])); return events


random.seed(165024)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 32)
    val = random.randrange(256)
    vret = 0 if random.random() < 0.5 else random.randrange(1, 1 << 32)

    # opcode 165 (enter at 0x14a56)
    ev = drive(0x14a56, 165, ident, val, vret)
    if vret != 0:
        assert ev == [("validate", FRAMEP, val & 0xff), ("done",)], ("165", ev)
    else:
        assert ev == [("validate", FRAMEP, val & 0xff),
                      ("sched", CB1, 0, 100, 0), ("sched", CB2, 0, 200, 0),
                      ("sendbyte", ident, 165, 1)], ("165", ev)

    # command_fail (enter at 0x14a24)
    ev = drive(0x14a24, 0, ident, val, vret)
    assert ev == [("finish", FN950C, 0, 1), ("sendbyte189", ident, 0)], ("fail", ev)
    n += 1
res = {"cases": n * 2, "op165": "validate -> 2 schedules + send 165", "fail": "0x94EE + send_byte189 0"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
