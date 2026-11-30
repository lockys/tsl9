import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
ALLOC = PROV + 112; COPY = PROV + 76; FREE = PROV + 104
Q92F2 = 0x92f2; Q9B02 = 0x9b02; QFA3C = 0xfa3c; SNAP = 0x13138
SCHED = 0x9124; TICK = 0x13dd4; EXTRA = 0xe20c
FAIL1 = 0x14a24; FAIL2 = 0x14a1e; FN960E = 0x960e
ALLOCFN = 0xa110c; COPYFN = 0xe04c; FREEFN = 0xf1a0c
OBJP = 0x20040000; FRAMEP = 0x20060000; RECP = 0x20030000
PADDR = {ALLOC: ALLOCFN, COPY: COPYFN, FREE: FREEFN}
STOPS = set(PADDR.values()) | {Q92F2, Q9B02, QFA3C, SNAP, SCHED, TICK, EXTRA, FAIL1, FAIL2, DONE}


def drive(frame, val, rec, alloc_ret, q92f2_ret):
    mem = dict(PADDR)
    for i, b in enumerate(frame):
        mem[FRAMEP + i] = b
    for i, b in enumerate(rec):
        mem[RECP + i] = b
    mem[GP + 84] = RECP
    for i in range(4):
        mem[SP + 188 + i] = (DONE >> (8 * i)) & 0xff   # epilogue restores ra from sp+188
    events = []
    pc = 0x14288
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a1": 163, "s0": FRAMEP, "s1": 0x55, "s2": val}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=2000)
        if pc == DONE:
            events.append(("done",)); return events, mem
        if pc == ALLOCFN:
            events.append(("alloc", r["a0"])); regs = dict(r, a0=alloc_ret); pc = r["ra"]
        elif pc == COPYFN:
            for j in range(r["a2"]):
                mem[r["a0"] + j] = mem.get(r["a1"] + j, 0)
            events.append(("copy", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=r["a0"]); pc = r["ra"]
        elif pc == FREEFN:
            events.append(("free", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == Q92F2:
            events.append(("validate", r["a0"], r["a1"])); regs = dict(r, a0=q92f2_ret); pc = r["ra"]
        elif pc == Q9B02:
            events.append(("adjustA", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == QFA3C:
            events.append(("adjustB",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SNAP:
            events.append(("transmit",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SCHED:
            events.append(("sched", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=1); pc = r["ra"]
        elif pc == TICK:
            events.append(("tick", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == EXTRA:
            events.append(("extra",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == FAIL1:
            events.append(("fail",)); return events, mem
        elif pc == FAIL2:
            events.append(("fail_unprintable",)); return events, mem


random.seed(16388)
n = 0
for _ in range(20000):
    val = 76 if random.random() < 0.8 else random.choice([0, 20, 77])
    frame = [random.randrange(256) for _ in range(76)]
    rec = [random.randrange(256) for _ in range(112)]
    alloc_ok = random.random() < 0.85
    alloc_ret = OBJP if alloc_ok else 0
    q92f2_ret = 0 if random.random() < 0.5 else random.randrange(1, 1 << 32)
    # sometimes force frame[36..39] printable so the valid path is reachable
    if random.random() < 0.5:
        for i in range(36, 40):
            frame[i] = random.randrange(32, 127)

    ev, mem = drive(frame, val, rec, alloc_ret, q92f2_ret)

    exp = []
    if val != 76:
        exp = [("fail",)]
    elif not alloc_ok:
        exp = [("alloc", 76), ("fail",)]
    else:
        exp.append(("alloc", 76))
        exp.append(("copy", OBJP, FRAMEP, 76))
        exp.append(("validate", OBJP + 4, 14))
        valid = (q92f2_ret == 0)
        unprintable = any(((frame[i] - 32) & 0xff) > 94 for i in range(36, 40))
        if unprintable:
            exp.append(("fail_unprintable",))
        else:
            exp.append(("free", OBJP))
            if not valid:
                exp.append(("fail",))
            else:
                orig_rec0, orig_rec3 = rec[0], rec[3]
                if ((orig_rec3 ^ frame[27]) & 16) != 0:
                    exp.append(("adjustA", (frame[27] >> 4) & 1))
                if ((orig_rec0 ^ frame[24]) & 7) != 0:
                    exp.append(("adjustB",))
                exp.append(("copy", RECP, FRAMEP + 24, 16))
                exp.append(("copy", RECP + 96, FRAMEP + 59, 16))
                exp.append(("transmit",))
                exp.append(("sched", FN960E, 0, 100, 0))
                exp.append(("tick", 0))
                new_rec4 = frame[28]   # record[4] overwritten by frame[24+4]
                if (new_rec4 & 8) != 0:
                    exp.append(("extra",))
                exp.append(("done",))
    assert ev == exp, (val, alloc_ok, q92f2_ret, ev, exp)
    n += 1
res = {"cases": n, "frame_len": 76, "transmit": "0x13138", "sched": "0x960E"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
