import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
ALLOC = PROV + 112; FIN = PROV + 104
ARM = 0x135e6; SCHED = 0x9124; DELIVER = 0x13f36
ALLOCFN, FINFN = 0xa110c, 0xf1a0c
OBJP = 0x20040000
PADDR = {ALLOC: ALLOCFN, FIN: FINFN}
STOPS = {ALLOCFN, FINFN, ARM, SCHED, DONE}


def drive(ident, sel, force, gp100, gp104, alloc_ret, arm_ret, sched_ret, fin_ret):
    mem = dict(PADDR)
    mem[GP + 100] = gp100; mem[GP + 104] = gp104
    events = []
    pc, regs = 0x13740, {"sp": SP, "gp": GP, "ra": DONE, "a0": ident, "a1": sel, "a2": force}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return r["a0"], events, mem
        if pc == ALLOCFN:
            events.append(("alloc", r["a0"])); regs = dict(r, a0=alloc_ret); pc = r["ra"]
        elif pc == ARM:
            events.append(("arm",)); regs = dict(r, a0=arm_ret); pc = r["ra"]
        elif pc == SCHED:
            events.append(("sched", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=sched_ret); pc = r["ra"]
        elif pc == FINFN:
            events.append(("finalize", r["a0"])); regs = dict(r, a0=fin_ret); pc = r["ra"]


random.seed(13740)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 16)
    sel = random.randrange(3)           # 0 or nonzero
    force = random.randrange(3)         # 0 or nonzero
    gp100 = random.randrange(1 << 32); gp104 = random.randrange(1 << 32)
    arm_ret = random.randrange(2)
    fin_ret = random.randrange(1 << 32)
    scenario = random.choice(["ok", "alloc_fail", "sched_fail"])
    alloc_ret = 0 if scenario == "alloc_fail" else OBJP
    sched_ret = 0 if scenario == "sched_fail" else (0x20050000 + random.randrange(256))

    ret, ev, mem = drive(ident, sel, force, gp100, gp104, alloc_ret, arm_ret, sched_ret, fin_ret)

    if scenario == "alloc_fail":
        assert ev == [("alloc", 12)] and ret == 0
        continue

    assert (mem[OBJP] | (mem[OBJP + 1] << 8)) == ident
    assert mem[OBJP + 2] == 0xB9
    pw = mem[OBJP + 4] | (mem[OBJP + 5] << 8) | (mem[OBJP + 6] << 16) | (mem[OBJP + 7] << 24)
    assert pw == (gp104 if sel else gp100), (hex(pw), sel)
    assert (mem[OBJP + 8] | (mem[OBJP + 9] << 8)) == 256

    idx = 1
    if force:
        delay = 100
        armed = False
    else:
        assert ev[1] == ("arm",)
        idx = 2
        delay = 100 if arm_ret else 10
        armed = True
    assert ev[idx] == ("sched", DELIVER, 0, delay, OBJP), (ev, delay, force, arm_ret)
    if scenario == "sched_fail":
        assert ret == 0 and len(ev) == idx + 1
    else:
        assert ev[idx + 1] == ("finalize", OBJP)
        assert ret == fin_ret
    # when forced, the trigger must NOT be called
    if force:
        assert ("arm",) not in ev
    n += 1
res = {"cases": n, "deliver": "0x13F36", "type": "0xB9", "payload_sel": "gp[104]/gp[100]", "force_delay": 100}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
