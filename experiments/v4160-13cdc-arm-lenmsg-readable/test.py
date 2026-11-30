import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
ALLOC = PROV + 112; COPY = PROV + 76; FIN = PROV + 104
ARM = 0x135e6; SCHED = 0x9124; DELIVER = 0x13eb4
ALLOCFN, COPYFN, FINFN = 0xa110c, 0xc0bbc, 0xf1a0c
OBJP = 0x20040000; SRCP = 0x20060000
PADDR = {ALLOC: ALLOCFN, COPY: COPYFN, FIN: FINFN}
STOPS = {ALLOCFN, COPYFN, FINFN, ARM, SCHED, DONE}


def drive(payload, length, alloc_ret, arm_ret, sched_ret, fin_ret):
    mem = dict(PADDR)
    for i, b in enumerate(payload):
        mem[SRCP + i] = b
    events = []
    pc, regs = 0x13cdc, {"sp": SP, "gp": GP, "ra": DONE, "a0": SRCP, "a1": length}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return r["a0"], events, mem
        if pc == ALLOCFN:
            events.append(("alloc", r["a0"])); regs = dict(r, a0=alloc_ret); pc = r["ra"]
        elif pc == COPYFN:
            for j in range(r["a2"]):
                mem[r["a0"] + j] = mem.get(r["a1"] + j, 0)
            events.append(("copy", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=r["a0"]); pc = r["ra"]
        elif pc == ARM:
            events.append(("arm",)); regs = dict(r, a0=arm_ret); pc = r["ra"]
        elif pc == SCHED:
            events.append(("sched", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=sched_ret); pc = r["ra"]
        elif pc == FINFN:
            events.append(("finalize", r["a0"])); regs = dict(r, a0=fin_ret); pc = r["ra"]


random.seed(13310)
n = 0
for _ in range(20000):
    length = random.randrange(1, 64)
    payload = [random.randrange(256) for _ in range(length)]
    arm_ret = random.randrange(2)
    fin_ret = random.randrange(1 << 32)
    scenario = random.choice(["ok", "alloc_fail", "sched_fail"])
    alloc_ret = 0 if scenario == "alloc_fail" else OBJP
    sched_ret = 0 if scenario == "sched_fail" else (0x20050000 + random.randrange(256))

    ret, ev, mem = drive(payload, length, alloc_ret, arm_ret, sched_ret, fin_ret)

    if scenario == "alloc_fail":
        assert ev == [("alloc", length + 1)] and ret == 0, ev
        continue

    assert ev[0] == ("alloc", length + 1)
    assert mem[OBJP] == length
    assert ev[1] == ("copy", OBJP + 1, SRCP, length), ev[1]
    assert [mem[OBJP + 1 + i] for i in range(length)] == payload
    assert ev[2] == ("arm",)
    delay = 100 if arm_ret else 10
    assert ev[3] == ("sched", DELIVER, 0, delay, OBJP), ev[3]
    if scenario == "sched_fail":
        assert ret == 0 and len(ev) == 4
    else:
        assert ev[4] == ("finalize", OBJP)
        assert ret == fin_ret
    n += 1
res = {"cases": n, "deliver": "0x13EB4", "prefix": "len@0"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
