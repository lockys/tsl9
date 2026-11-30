import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
TABLE = 0x2000c794
NOTFOUND = 0x14c7e; SCHED = 0x9124; SENDBYTE = 0x13f66; SECOND = 0x141d6
TICK = 0x13dd4
OPCODE = 100  # a first-level "default" opcode
STOPS = {NOTFOUND, SCHED, SENDBYTE, SECOND, DONE}


def drive(ident, tb, ptr, val):
    mem = {}
    for i, b in enumerate(tb):
        mem[TABLE + i] = b
    events = []
    pc, regs = 0x14056, {"sp": SP, "gp": GP, "ra": DONE,
                         "a0": ident, "a1": OPCODE, "a2": ptr, "a3": val}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=600)
        if pc == DONE:
            return events + [("return",)]
        if pc == NOTFOUND:
            events.append(("notfound",)); return events
        elif pc == SCHED:
            events.append(("sched", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=1); pc = r["ra"]
        elif pc == SENDBYTE:
            events.append(("sendbyte", r["a0"], r["a1"], r["a2"])); return events
        elif pc == SECOND:
            events.append(("second",)); return events


random.seed(14090)
n = 0
for _ in range(20000):
    tb = [random.randrange(256) for _ in range(12)]
    id0 = tb[2] | (tb[3] << 8); id1 = tb[6] | (tb[7] << 8)
    pick = random.random()
    if pick < 0.35:
        ident = id0
    elif pick < 0.7:
        ident = id1
    else:
        ident = random.randrange(1 << 32)   # likely not found
    ptr = random.randrange(1 << 32); val = random.randrange(1 << 32)
    ev = drive(ident, tb, ptr, val)

    if ident == id0:
        i = 0
    elif ident == id1:
        i = 1
    else:
        i = None
    if i is None:
        exp = [("notfound",)]
    else:
        active = tb[4 + i * 4]
        if active == 0:
            exp = [("sched", TICK, 0, 300, 0), ("sendbyte", ident, 168, 255)]
        else:
            exp = [("second",)]
    assert ev == exp, (ident, id0, id1, ev, exp)
    n += 1
res = {"cases": n, "table": "0x2000C794", "notfound": "0x14C7E", "second_level": "0x141D6"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
