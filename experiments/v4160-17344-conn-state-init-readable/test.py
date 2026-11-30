import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
C81AA = 0x81aa; C171DE = 0x171de; C9792 = 0x9792; C9124 = 0x9124; C1061C = 0x1061c
P92 = PROV + 92; P92FN = 0x50092
CB = 0x13D48   # auipc(0x17378) + 0xffffd000 - 1584
PADDR = {P92: P92FN}
STOPS = {C81AA, C171DE, C9792, C9124, C1061C, P92FN, DONE}


def drive(a0, a1, r81, r171de, r9792, gp365):
    mem = dict(PADDR)
    mem[GP + 365] = gp365 & 0xff
    ev = []
    pc, regs = 0x17344, {"sp": SP, "gp": GP, "ra": DONE, "a0": a0, "a1": a1}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return ("ret", r["a0"] & M), ev, mem.get(GP + 364, None)
        if pc == C1061C:
            ev.append(("1061c", r["a0"])); return ("tail1061c", r["a0"] & M), ev, mem.get(GP + 364, None)
        if pc == C81AA:
            ev.append(("81aa",)); regs = dict(r, a0=r81); pc = r["ra"]
        elif pc == C171DE:
            ev.append(("171de",)); regs = dict(r, a0=r171de); pc = r["ra"]
        elif pc == C9792:
            ev.append(("9792", r["a0"])); regs = dict(r, a0=r9792); pc = r["ra"]
        elif pc == P92FN:
            ev.append(("p92", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C9124:
            ev.append(("9124", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=0); pc = r["ra"]


def model(a0, a1, r81, r171de, r9792, gp365):
    ev = []
    s0, s1 = a0, a1
    if a0 != 0:
        ev.append(("81aa",))
        if (r81 & M) == 0:
            return ("ret", 0), ev, None   # a0 = r81 = 0; gp[364] not written
    # body
    ev.append(("171de",))
    a0cur = r171de & M
    if s1 != 0:
        ev.append(("9792", s0))
        a0cur = r9792 & M
    gp364 = s0 & 0xff
    if s0 != 0:
        return ("ret", a0cur), ev, gp364
    ev.append(("p92", gp365 & 0xff, 1))
    ev.append(("9124", CB, 0, 20, 0))
    ev.append(("1061c", 0))
    return ("tail1061c", 0), ev, gp364


random.seed(0x17344 & 0xffff)
n = 0
for _ in range(20000):
    a0 = random.choice([0, random.randrange(1, 1 << 32)])
    a1 = random.choice([0, random.randrange(1, 1 << 32)])
    r81 = random.choice([0, 1, random.randrange(1 << 32)])
    r171de = random.randrange(1 << 32)
    r9792 = random.randrange(1 << 32)
    gp365 = random.randrange(256)
    g_end, g_ev, g_gp364 = drive(a0, a1, r81, r171de, r9792, gp365)
    e_end, e_ev, e_gp364 = model(a0, a1, r81, r171de, r9792, gp365)
    assert g_end == e_end and g_ev == e_ev, (hex(a0), hex(a1), r81, g_end, e_end, g_ev, e_ev)
    if e_gp364 is not None:
        assert g_gp364 == e_gp364, (hex(a0), g_gp364, e_gp364)
    n += 1

res = {"cases": n,
       "a0!=0": "0x81AA(); if 0 -> return 0",
       "body": "gp[364]=a0; 0x171DE(); if a1!=0 0x9792(a0); if a0!=0 return",
       "a0==0": "prov92(gp[365],1); 0x9124(0x13D48,0,20,0); tailcall 0x1061C()"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
