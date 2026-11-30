import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
REBUILD = 0x1330a; SCHED = 0x9124; SENDBYTE = 0x13f66
CB1, CB2 = 0x8e18, 0x99e8
STOPS = {REBUILD, SCHED, SENDBYTE, DONE}


def drive(ident, channel):
    mem = {}
    events = []
    pc, regs = 0x1400c, {"sp": SP, "gp": GP, "ra": DONE, "a0": ident, "a1": channel}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return events + [("return",)]
        if pc == REBUILD:
            events.append(("rebuild",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SCHED:
            events.append(("sched", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=1); pc = r["ra"]
        elif pc == SENDBYTE:
            events.append(("sendbyte", r["a0"], r["a1"], r["a2"])); return events


random.seed(14012)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 32)
    channel = random.randrange(1 << 32)
    ev = drive(ident, channel)
    exp = [("rebuild",),
           ("sched", CB1, 0, 100, 0),
           ("sched", CB2, 0, 200, 0),
           ("sendbyte", ident, channel, 1)]
    assert ev == exp, (ev, exp)
    n += 1
res = {"cases": n, "cb_100": "0x8E18", "cb_200": "0x99E8", "final_byte": 1}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
