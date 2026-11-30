import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
REG = 0x90b0; REFRESH = 0x13d48; DONEFN = 0x81aa; SCHED = 0x9124
SELF = 0x13dd4; FOLLOWUP = 0x13f88
STOPS = {REG, REFRESH, DONEFN, SCHED, DONE}


def drive(done_val):
    mem = {}
    events = []
    pc, regs = 0x13dd4, {"sp": SP, "gp": GP, "ra": DONE}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            events.append(("return",)); return events
        if pc == REG:
            events.append(("register", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == REFRESH:
            events.append(("refresh",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == DONEFN:
            events.append(("done",)); regs = dict(r, a0=done_val); pc = r["ra"]
        elif pc == SCHED:
            events.append(("sched", r["a0"], r["a1"], r["a2"], r["a3"])); return events


random.seed(13344)
n = 0
for _ in range(20000):
    done_val = 0 if random.random() < 0.5 else random.randrange(1, 1 << 32)
    ev = drive(done_val)
    exp = [("register", SELF), ("refresh",), ("done",)]
    if done_val != 0:
        exp.append(("return",))
    else:
        exp.append(("sched", FOLLOWUP, 0, 300, 0))
    assert ev == exp, (done_val, ev, exp)
    n += 1
res = {"cases": n, "self": "0x13DD4", "followup": "0x13F88", "delay": 300}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
