import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
C8440 = 0x8440; CABF2 = 0xabf2; C9FC2 = 0x9fc2
P56, P88 = PROV + 56, PROV + 88
P56FN, P88FN = 0x50056, 0x50088
GP84 = GP + 84; GP365 = GP + 365
PTR = 0x20005400
PADDR = {P56: P56FN, P88: P88FN}
STOPS = {C8440, CABF2, C9FC2, P56FN, P88FN, DONE}


def drive(r8440, rabf2, r9fc2, r56, typ, flag4, flag8, gp365):
    mem = dict(PADDR)
    for i in range(4):
        mem[(GP84 + i) & M] = (PTR >> (8 * i)) & 0xff
    mem[PTR + 3] = typ & 0xff
    mem[PTR + 4] = flag4 & 0xff
    mem[PTR + 8] = flag8 & 0xff
    mem[GP365] = gp365 & 0xff
    ev = []
    pc, regs = 0x171de, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    rets = {C8440: r8440, CABF2: rabf2, C9FC2: r9fc2, P56FN: r56}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=600)
        if pc == DONE:
            return ev
        if pc == P88FN:
            ev.append(("p88", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc in rets:
            name = {C8440: "8440", CABF2: "abf2", C9FC2: "9fc2", P56FN: "p56"}[pc]
            ev.append((name,)); regs = dict(r, a0=rets[pc]); pc = r["ra"]


def model(r8440, rabf2, r9fc2, r56, typ, flag4, flag8, gp365):
    ev = [("8440",)]
    if (r8440 & M) == 0:
        return ev
    t = typ & 15
    if t == 15:
        ev.append(("abf2",))
        if (rabf2 & M) != 0:
            if (flag8 & 16) == 0:
                return ev
            ev.append(("9fc2",))
            if (r9fc2 & M) == 0:
                return ev
        s0 = 1
    else:
        s0 = t
    ev.append(("p56",))
    if s0 <= 1:
        base, mod = 2000, 1001
    elif s0 == 2:
        base, mod = 3000, 2001
    else:
        base, mod = (s0 - 2) * 5000, 5001
    rnd = (r56 & M) % mod
    if flag4 & 1:
        base = (base + rnd) & M
    interval = ((base * 1000) & M) // 625
    ev.append(("p88", gp365 & 0xff, 1, interval & M))
    ev.append(("p88", gp365 & 0xff, 2, 80))
    return ev


random.seed(0x171de & 0xffff)
n = 0
for _ in range(20000):
    r8440 = random.choice([0, random.randrange(1, 1 << 32)])
    rabf2 = random.choice([0, random.randrange(1, 1 << 32)])
    r9fc2 = random.choice([0, random.randrange(1, 1 << 32)])
    r56 = random.randrange(1 << 32)
    typ = random.choice([0, 1, 2, 3, 7, 14, 15])
    flag4 = random.randrange(256)
    flag8 = random.randrange(256)
    gp365 = random.randrange(256)
    got = drive(r8440, rabf2, r9fc2, r56, typ, flag4, flag8, gp365)
    exp = model(r8440, rabf2, r9fc2, r56, typ, flag4, flag8, gp365)
    assert got == exp, (r8440, rabf2, r9fc2, r56, typ, flag4, flag8, got, exp)
    n += 1

res = {"cases": n,
       "guard": "0x8440()==0 -> return; type==15 uses 0xABF2/[struct+8]&16/0x9FC2 gating (eff type=1)",
       "interval": "base(type)+rnd(if [struct+4]&1); provider+88(gp[365],1,base*1000/625); provider+88(gp[365],2,80)",
       "base_mod": "type<=1:2000/1001; ==2:3000/2001; >=3:(type-2)*5000/5001"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
