import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C171DE = 0x171de; C829E = 0x829e; CA2EE = 0xa2ee; C13D48 = 0x13d48
STOPS = {C171DE, C829E, CA2EE, C13D48, DONE}
PTR = 0x20005200           # *(gp+84)


def drive(flags, b3, b8, r829):
    mem = {}
    for i in range(4):
        mem[(GP + 84 + i) & M] = (PTR >> (8 * i)) & 0xff
    mem[PTR + 3] = b3 & 0xff
    mem[PTR + 8] = b8 & 0xff
    ev = []
    pc, regs = 0x172b6, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0, "a1": flags}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return r["a0"], ev
        if pc == C171DE:
            ev.append(("171de",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C829E:
            ev.append(("829e",)); regs = dict(r, a0=r829); pc = r["ra"]
        elif pc == CA2EE:
            ev.append(("a2ee", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C13D48:
            ev.append(("13d48",)); regs = dict(r, a0=0); pc = r["ra"]


def model(flags, b3, b8, r829):
    ev = []
    if flags & 1:
        ev.append(("171de",))
        hi = b8 & 15
        typ = b3 & 15
        if typ == 15:
            ev.append(("829e",))
            if (r829 & M) == 1:
                hi = min(hi, 3)
        ev.append(("a2ee", hi))
        return (flags ^ 1) & M, ev
    if flags & 2:
        ev.append(("13d48",))
        return (flags ^ 2) & M, ev
    return 0, ev


random.seed(0x172b6 & 0xffff)
n = 0
for _ in range(20000):
    flags = random.randrange(1 << 32)
    b3 = random.randrange(256)
    b8 = random.randrange(256)
    r829 = random.choice([0, 1, 2, random.randrange(1 << 32)])
    got_ret, got_ev = drive(flags, b3, b8, r829)
    exp_ret, exp_ev = model(flags, b3, b8, r829)
    assert got_ret == exp_ret and got_ev == exp_ev, (hex(flags), b3, b8, r829, got_ret, exp_ret, got_ev, exp_ev)
    n += 1

res = {"cases": n,
       "bit0": "0x171DE(); hi=struct[8]&15; if (struct[3]&15)==15 and 0x829E()==1: hi=min(hi,3); 0xA2EE(hi); ret flags^1",
       "bit1": "0x13D48(); ret flags^2",
       "else": "ret 0"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
