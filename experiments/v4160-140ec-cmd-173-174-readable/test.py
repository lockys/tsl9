import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
VALIDATE = 0x92f2; REG = 0x90b0; BUSY = 0x81aa; RELEASE = 0x9ef0
EXTRA = 0xe20c; SENDBYTE = 0x13f66; RESET = 0x1400c
FOLLOWUP = 0x13f88
STOPS = {VALIDATE, REG, BUSY, RELEASE, EXTRA, SENDBYTE, RESET, DONE}


def drive(opcode, ident, ptr, val, validate_ret, busy_ret):
    mem = {}
    events = []
    pc, regs = 0x14056, {"sp": SP, "gp": GP, "ra": DONE,
                         "a0": ident, "a1": opcode, "a2": ptr, "a3": val}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=600)
        if pc == DONE:
            return events + [("return",)]
        if pc == VALIDATE:
            events.append(("validate", r["a0"], r["a1"])); regs = dict(r, a0=validate_ret); pc = r["ra"]
        elif pc == REG:
            events.append(("register", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == BUSY:
            events.append(("busy",)); regs = dict(r, a0=busy_ret); pc = r["ra"]
        elif pc == RELEASE:
            events.append(("release", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == EXTRA:
            events.append(("extra",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SENDBYTE:
            events.append(("sendbyte", r["a0"], r["a1"], r["a2"])); return events
        elif pc == RESET:
            events.append(("reset", r["a0"], r["a1"])); return events


random.seed(14174)
n = 0
for _ in range(20000):
    opcode = random.choice([173, 174])
    ident = random.randrange(1 << 32)
    ptr = random.randrange(1 << 32)
    val = random.randrange(1 << 32)
    validate_ret = 0 if random.random() < 0.5 else random.randrange(1, 1 << 32)
    busy_ret = 0 if random.random() < 0.5 else random.randrange(1, 1 << 32)
    ev = drive(opcode, ident, ptr, val, validate_ret, busy_ret)

    exp = [("validate", ptr, val & 0xff)]
    if validate_ret != 0:
        exp.append(("return",))
    else:
        exp.append(("register", FOLLOWUP))
        exp.append(("busy",))
        if opcode == 174:
            if busy_ret != 0:
                exp.append(("release", 0)); exp.append(("extra",))
            exp.append(("sendbyte", ident, 174, 1))
        else:   # 173
            if busy_ret != 0:
                exp.append(("release", 0))
            exp.append(("reset", ident, 173))
    assert ev == exp, (opcode, validate_ret, busy_ret, ev, exp)
    n += 1
res = {"cases": n, "followup": "0x13F88", "ops": [173, 174]}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
