import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
SENDBYTE = 0x13f66; SLOTOP = 0x13e0e; TICK = 0x13dd4
PTRP = 0x20050000; RECP = 0x20030000
REF = [0x41, 0x61, 0x42, 0x62]
STOPS = {SENDBYTE, SLOTOP, TICK, DONE}


def drive(ident, ptr_bytes, val, rec_bytes):
    mem = {}
    for i, b in enumerate(ptr_bytes):
        mem[PTRP + i] = b
    mem[GP + 84] = RECP
    for i, b in enumerate(rec_bytes):
        mem[RECP + i] = b
    events = []
    pc, regs = 0x14056, {"sp": SP, "gp": GP, "ra": DONE,
                         "a0": ident, "a1": 168, "a2": PTRP, "a3": val}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=600)
        if pc == DONE:
            return events + [("return",)]
        if pc == SENDBYTE:
            events.append(("sendbyte", r["a0"], r["a1"], r["a2"])); return events
        elif pc == SLOTOP:
            events.append(("slotop", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == TICK:
            events.append(("tick", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]


random.seed(14168)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 32)
    val = 4 if random.random() < 0.8 else random.choice([0, 1, 3, 5])
    rec = [random.randrange(256) for _ in range(16)]
    ref_slot = rec[12:16]
    ptr = [random.randrange(256) for _ in range(4)]
    # bias toward matching references so both branches get exercised
    for i in range(4):
        rp = random.random()
        if rp < 0.3:
            ptr[i] = REF[i]
        elif rp < 0.6:
            ptr[i] = ref_slot[i]
    ev = drive(ident, ptr, val, rec)

    if val != 4:
        exp = [("return",)]
    else:
        match = all(ptr[i] == rec[12 + i] or ptr[i] == REF[i] for i in range(4))
        if match:
            exp = [("slotop", ident, 1), ("tick", 0), ("return",)]
        else:
            exp = [("sendbyte", ident, 168, 0)]
    assert ev == exp, (val, ptr, rec[12:16], ev, exp)
    n += 1
res = {"cases": n, "requires_val": 4, "ref": "0x62426141", "ref_slot": "record[12..15]"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
