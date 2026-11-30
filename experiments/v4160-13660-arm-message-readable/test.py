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


def drive(ident, gp96, alloc_ret, arm_ret, sched_ret, fin_ret):
    mem = dict(PADDR)
    mem[GP + 96] = gp96
    events = []
    pc, regs = 0x13660, {"sp": SP, "gp": GP, "ra": DONE, "a0": ident}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return r["a0"], events, mem
        if pc == ALLOCFN:
            events.append(("alloc", r["a0"]))         # a0 = size (12)
            regs = dict(r, a0=alloc_ret); pc = r["ra"]
        elif pc == ARM:
            events.append(("arm",))
            regs = dict(r, a0=arm_ret); pc = r["ra"]
        elif pc == SCHED:
            events.append(("sched", r["a0"], r["a1"], r["a2"], r["a3"]))
            regs = dict(r, a0=sched_ret); pc = r["ra"]
        elif pc == FINFN:
            events.append(("finalize", r["a0"]))
            regs = dict(r, a0=fin_ret); pc = r["ra"]


random.seed(13660)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 16)
    gp96 = random.randrange(1 << 32)
    arm_ret = random.randrange(2)
    fin_ret = random.randrange(1 << 32)
    scenario = random.choice(["ok", "alloc_fail", "sched_fail"])
    alloc_ret = 0 if scenario == "alloc_fail" else OBJP
    sched_ret = 0 if scenario == "sched_fail" else (0x20050000 + random.randrange(256))

    ret, ev, mem = drive(ident, gp96, alloc_ret, arm_ret, sched_ret, fin_ret)

    if scenario == "alloc_fail":
        assert ev == [("alloc", 12)], ev
        assert ret == 0, ret
        continue

    # header writes
    assert (mem[OBJP] | (mem[OBJP + 1] << 8)) == ident
    assert mem[OBJP + 2] == 0xAB
    pw = mem[OBJP + 4] | (mem[OBJP + 5] << 8) | (mem[OBJP + 6] << 16) | (mem[OBJP + 7] << 24)
    assert pw == gp96, (hex(pw), hex(gp96))
    assert (mem[OBJP + 8] | (mem[OBJP + 9] << 8)) == 256
    delay = 100 if arm_ret else 10
    assert ev[0] == ("alloc", 12)
    assert ev[1] == ("arm",)
    assert ev[2] == ("sched", DELIVER, 0, delay, OBJP), ev[2]
    if scenario == "sched_fail":
        assert ret == 0, ret
        assert len(ev) == 3
    else:
        assert ev[3] == ("finalize", OBJP), ev[3]
        assert ret == fin_ret, (hex(ret), hex(fin_ret))
    n += 1
res = {"cases": n, "deliver": "0x13F36", "msg_bytes": 12, "type": "0xAB", "flags": 256}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
