import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P108, P104, P464, P460 = PROV + 108, PROV + 104, PROV + 464, PROV + 460
P108FN, P104FN, P464FN, P460FN = 0x50108, 0x50104, 0x50464, 0x50460
C173EE = 0x173ee
G_A = 0x2000C7A9   # byte arg to provider+460
G_B = 0x2000C7AA   # &G_B passed to provider+460
PADDR = {P108: P108FN, P104: P104FN, P464: P464FN, P460: P460FN}
STOPS = {P108FN, P104FN, P464FN, P460FN, C173EE, DONE}


def drive(code, r108, ga):
    mem = dict(PADDR)
    mem[G_A] = ga & 0xff
    ev = []
    pc, regs = 0x17476, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0, "a1": code}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return r["a0"] & M, ev
        if pc == P108FN:
            ev.append(("p108",)); regs = dict(r, a0=r108); pc = r["ra"]
        elif pc == P104FN:
            ev.append(("p104",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == P464FN:
            ev.append(("p464",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == P460FN:
            ev.append(("p460", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C173EE:
            ev.append(("173ee", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]


def model(code, r108, ga):
    if code & 0x8000:
        ev = [("p108",)]
        if (r108 & M) != 0:
            ev.append(("p104",))
        return (0x8000 ^ code) & M, ev
    if code & 1:
        return (code ^ 1) & M, [("p464",), ("p460", G_B, ga & 0xff, 255, 255)]
    if code & 2:
        return (code ^ 2) & M, [("173ee", 1)]
    return 0, []


random.seed(0x17476 & 0xffff)
n = 0
for _ in range(20000):
    code = random.randrange(1 << 32)
    r108 = 0 if random.random() < 0.5 else random.randrange(1, 1 << 32)
    ga = random.randrange(256)
    got_ret, got_ev = drive(code, r108, ga)
    exp_ret, exp_ev = model(code, r108, ga)
    assert got_ret == exp_ret and got_ev == exp_ev, (hex(code), r108, ga, got_ret, exp_ret, got_ev, exp_ev)
    n += 1

res = {"cases": n,
       "dispatch": "bit15->prov108/104; bit0->prov464+prov460(&0x2000C7AA,[0x2000C7A9],255,255); bit1->0x173EE(1); else 0",
       "return": "0x8000^code / code^1 / code^2 / 0"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
