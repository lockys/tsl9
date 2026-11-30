import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
SLOTOP = 0x13e0e; SCHED = 0x9124; SENDBYTE = 0x13f66
TICK = 0x13dd4; FILL = PROV + 72; FILLFN = 0xe048
TABLE = 0x2000c794
PADDR = {FILL: FILLFN}


def drive_newconn(ident):
    mem = {}
    for i in range(4):
        mem[SP + 188 + i] = (DONE >> (8 * i)) & 0xff
    events = []
    pc = 0x14c7e
    regs = {"sp": SP, "gp": GP, "ra": DONE, "s1": ident, "s0": 0}
    stops = {SLOTOP, SCHED, SENDBYTE, DONE}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=stops, limit=400)
        if pc == DONE:
            return events + [("done",)]
        if pc == SLOTOP:
            events.append(("slotop", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SCHED:
            events.append(("sched", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=1); pc = r["ra"]
        elif pc == SENDBYTE:
            events.append(("sendbyte", r["a0"], r["a1"], r["a2"])); return events


def drive_init():
    mem = dict(PADDR)
    # seed table with garbage
    for i in range(10):
        mem[TABLE + i] = random.randrange(1, 256)
    pc = 0x14c8a
    regs = {"sp": SP, "gp": GP, "ra": DONE}
    stops = {FILLFN, DONE}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=stops, limit=400)
        if pc == DONE:
            return [mem.get(TABLE + i, 0) for i in range(10)]
        if pc == FILLFN:
            for j in range(r["a2"]):
                mem[r["a0"] + j] = r["a1"] & 0xff
            regs = dict(r, a0=0); pc = r["ra"]


random.seed(14726)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 32)
    ev = drive_newconn(ident)
    assert ev == [("slotop", ident, 2), ("sched", TICK, 0, 300, 0), ("sendbyte", ident, 168, 255)], ev

    tb = drive_init()
    exp = [0] * 10
    exp[2] = 0xFE; exp[3] = 0xFF   # slot0 id = 0xFFFE
    exp[6] = 0xFE; exp[7] = 0xFF   # slot1 id = 0xFFFE
    assert tb == exp, tb
    n += 1
res = {"cases": n * 2, "newconn": "insert + sched 0x13DD4 + send 168/255", "init": "both slots 0xFFFE"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
