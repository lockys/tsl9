import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
SVC2 = 0x12660; DISP = 0x13e98; COPY = PROV + 76; COPYFN = 0xe04c
A12EE6 = 0x12ee6; SVCCTRL = 0x1264e; ARMMSG2 = 0x136d0; SCHED = 0x9124
FAIL189 = 0x14a34; CB960E = 0x960e
FRAMEP = 0x20060000; STORE = 0x20070000
PADDR = {COPY: COPYFN}
STOPS = {SVC2, DISP, COPYFN, A12EE6, SVCCTRL, ARMMSG2, SCHED, FAIL189, DONE}


def drive(entry, ident, frame, val):
    mem = dict(PADDR)
    for i, b in enumerate(frame):
        mem[FRAMEP + i] = b
    mem[GP + 88] = STORE
    for i in range(4):
        mem[SP + 188 + i] = (DONE >> (8 * i)) & 0xff
    events = []
    pc = entry
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a1": 186, "s0": FRAMEP, "s1": ident, "s2": val}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=1200)
        if pc == DONE:
            events.append(("done",)); return events, mem
        if pc == SVC2:
            events.append(("svc2",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == DISP:
            events.append(("dispatch", r["a0"], r["a1"], r["a2"], r["a3"])); return events, mem
        elif pc == COPYFN:
            for j in range(r["a2"]):
                mem[r["a0"] + j] = mem.get(r["a1"] + j, 0)
            events.append(("copy", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=r["a0"]); pc = r["ra"]
        elif pc == A12EE6:
            events.append(("a12ee6",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SVCCTRL:
            events.append(("svcctrl", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == ARMMSG2:
            events.append(("armmsg2", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SCHED:
            events.append(("sched", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=1); pc = r["ra"]
        elif pc == FAIL189:
            events.append(("fail189", r["a0"] if "a0" in r else None)); return events, mem


random.seed(1860)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 32)
    frame = [random.randrange(256) for _ in range(256)]
    if random.random() < 0.5:
        frame[255] = 90
    val = random.choice([256, 0, 100, 256])

    # 0x14B3A (frame[0]==1 branch)
    ev, mem = drive(0x14b3a, ident, frame, val)
    assert ev == [("svc2",), ("dispatch", ident, 186, FRAMEP, 1)], ("b3a", ev)

    # 0x14B50 (save branch)
    ev, mem = drive(0x14b50, ident, frame, val)
    if val != 256:
        assert ev == [("done",)], ("b50", val, ev)
    elif frame[255] != 90:
        assert ev[0][0] == "fail189", ("b50", ev)
    else:
        exp = [("copy", STORE, FRAMEP, 256), ("a12ee6",), ("svcctrl", 1, 0),
               ("armmsg2", ident), ("sched", CB960E, 0, 100, 0), ("done",)]
        assert ev == exp, ("b50", ev, exp)
        assert [mem[STORE + k] for k in range(256)] == frame
    n += 1
res = {"cases": n * 2, "b3a": "svc2 + dispatch 186", "b50": "save 256B to *(gp+88)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
