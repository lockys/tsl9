import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P108, P104, P492, P88 = PROV + 108, PROV + 104, PROV + 492, PROV + 88
P108FN, P104FN, P492FN, P88FN = 0x50108, 0x50104, 0x50492, 0x50088
C197B8 = 0x197b8
GP388 = GP + 388
PADDR = {P108: P108FN, P104: P104FN, P492: P492FN, P88: P88FN}
STOPS = {P108FN, P104FN, P492FN, P88FN, C197B8, DONE}


def drive(a1, r108, gp388):
    mem = dict(PADDR)
    mem[GP388] = gp388
    ev = []
    pc, regs = 0x1995c, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0, "a1": a1}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return r["a0"], ev
        if pc == P108FN:
            ev.append(("p108",)); regs = dict(r, a0=r108); pc = r["ra"]
        elif pc == P104FN:
            ev.append(("p104",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == P492FN:
            ev.append(("p492",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == P88FN:
            ev.append(("p88", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C197B8:
            ev.append(("c197b8",)); regs = dict(r, a0=0); pc = r["ra"]


def model(a1, r108, gp388):
    ev = []
    if a1 & 0x8000:                       # bit15 (int16 sign) set
        ev.append(("p108",))
        if (r108 & M) != 0:
            ev.append(("p104",))
        return (0x8000 ^ a1) & M, ev
    if a1 & 1:                            # bit0 set
        return (a1 ^ 1) & M, ev
    if a1 & (1 << 13):                    # bit13 set
        ev.append(("p492",)); ev.append(("c197b8",))
        ev.append(("p88", gp388, 0x2000, 0x2ee00))
        return (0x2000 ^ a1) & M, ev
    if a1 & (1 << 14):                    # bit14 set
        ev.append(("p88", gp388, 0x4000, 1600))
        return (0x4000 ^ a1) & M, ev
    return 0, ev


random.seed(0x1995c & 0xffff)
n = 0
for _ in range(20000):
    a1 = random.randrange(1 << 32)
    r108 = 0 if random.random() < 0.5 else random.randrange(1, 1 << 32)
    gp388 = random.randrange(256)
    got_ret, got_ev = drive(a1, r108, gp388)
    exp_ret, exp_ev = model(a1, r108, gp388)
    assert got_ret == exp_ret and got_ev == exp_ev, (hex(a1), r108, gp388, got_ret, exp_ret, got_ev, exp_ev)
    n += 1

res = {"cases": n, "dispatch": "bit15->prov108/104; bit0->a1^1; bit13->prov492+197b8+prov88; bit14->prov88; else 0"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
