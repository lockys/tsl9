import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
COPY = PROV + 76; COPYFN = 0xe04c
TRANSMIT = 0x13138; SLOTOP = 0x13e0e; SENDBYTE = 0x13f66; SCHED = 0x9124
CB1 = 0x8e18
FRAMEP = 0x20060000; RECP = 0x20030000
PADDR = {COPY: COPYFN}
STOPS = {COPYFN, TRANSMIT, SLOTOP, SENDBYTE, SCHED, DONE}


def drive(ident, frame, val, rec):
    mem = dict(PADDR)
    for i, b in enumerate(frame):
        mem[FRAMEP + i] = b
    for i, b in enumerate(rec):
        mem[RECP + i] = b
    mem[GP + 84] = RECP
    for i in range(4):
        mem[SP + 188 + i] = (DONE >> (8 * i)) & 0xff
    events = []
    pc = 0x1439e
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a1": 169, "s0": FRAMEP, "s1": ident, "s2": val}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=800)
        if pc == DONE:
            events.append(("done",)); return events, mem
        if pc == COPYFN:
            for j in range(r["a2"]):
                mem[r["a0"] + j] = mem.get(r["a1"] + j, 0)
            events.append(("copy", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=r["a0"]); pc = r["ra"]
        elif pc == TRANSMIT:
            events.append(("transmit",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SLOTOP:
            events.append(("slotop", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SENDBYTE:
            events.append(("sendbyte", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SCHED:
            events.append(("sched", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=1); pc = r["ra"]


random.seed(169169)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 32)
    val = random.randrange(0, 50)
    frame = [random.randrange(256) for _ in range(26)]
    rec = [random.randrange(256) for _ in range(112)]
    # bias to sometimes match frame[18..21] with record[12..15]
    if random.random() < 0.5:
        for i in range(4):
            frame[18 + i] = rec[12 + i]
    ev, mem = drive(ident, frame, val, rec)

    if val <= 25:
        exp = [("sendbyte", ident, 169, 2), ("done",)]
    else:
        match = all(frame[18 + i] == rec[12 + i] for i in range(4))
        if not match:
            exp = [("sendbyte", ident, 169, 0), ("done",)]
        else:
            exp = [("copy", RECP + 12, FRAMEP + 22, 4), ("transmit",),
                   ("slotop", ident, 0), ("sendbyte", ident, 169, 1),
                   ("sched", CB1, 0, 100, 0), ("done",)]
    assert ev == exp, (val, ev, exp)
    if val > 25 and all(frame[18 + i] == rec[12 + i] for i in range(4)):
        assert [mem[RECP + 12 + k] for k in range(4)] == frame[22:26]
    n += 1
res = {"cases": n, "match_cmp": "frame[18..21]==record[12..15]", "update": "record[12..15]<-frame[22..25]"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
