import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P88 = PROV + 88; P88FN = 0x50088
C90B0 = 0x90b0
RETRY = 0x176A0   # auipc(0x17686) + 26
GP378 = GP + 378; GP379 = GP + 379
PADDR = {P88: P88FN}
STOPS = {P88FN, C90B0, DONE}


def drive(flag, gp378, gp379):
    mem = dict(PADDR)
    mem[GP378] = gp378 & 0xff
    mem[GP379] = gp379 & 0xff
    ev = []
    pc, regs = 0x17666, {"sp": SP, "gp": GP, "ra": DONE, "a0": flag}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, mem.get(GP378, 0) & 0xff
        if pc == P88FN:
            ev.append(("p88", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C90B0:
            ev.append(("90b0", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x17666 & 0xffff)
n = 0
for _ in range(20000):
    flag = random.choice([0, random.randrange(1, 1 << 32)])
    gp378 = random.choice([0, random.randrange(1, 256)])
    gp379 = random.randrange(256)
    ev, new378 = drive(flag, gp378, gp379)

    exp = [("p88", gp379, 1, 2)]
    exp_new = gp378 & 0xff
    if flag == 0 and (gp378 & 0xff) == 0:
        exp.append(("90b0", RETRY))
        exp_new = 1
    assert ev == exp, (flag, gp378, gp379, ev, exp)
    assert new378 == exp_new, (flag, gp378, new378, exp_new)
    n += 1

res = {"cases": n,
       "seq": "prov88(gp[379],1,2); if flag==0 and gp[378]==0: 0x90B0(0x176A0); gp[378]=1"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
