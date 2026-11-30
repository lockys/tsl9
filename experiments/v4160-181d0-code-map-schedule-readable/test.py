import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C9124 = 0x9124; C1802E = 0x1802e
CB = 0x181A0   # auipc(0x181f8) - 88
STOPS = {C9124, C1802E, DONE}


def smap(code):
    c = code & M
    if c == 1:
        return 1
    if c == M:            # -1
        return 2
    sc = c - (1 << 32) if c >= 0x80000000 else c
    if 1 < sc:            # signed: code > 1
        return 32
    return 16


def drive(code, r1802e):
    mem = {}
    ev = []
    pc, regs = 0x181d0, {"sp": SP, "gp": GP, "ra": DONE, "a0": code}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ("ret", r["a0"] & M), ev
        if pc == C9124:
            ev.append(("9124", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C1802E:
            ev.append(("1802e", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=r1802e); pc = r["ra"]


random.seed(0x181d0 & 0xffff)
n = 0
specials = [0, 1, M, 2, 0x80000000, 0xFFFFFFFE, 3]
for _ in range(20000):
    code = random.choice(specials) if random.random() < 0.3 else random.randrange(1 << 32)
    r1802e = random.randrange(1 << 32)
    got_end, got_ev = drive(code, r1802e)
    s0 = smap(code)
    exp_ev = [("9124", CB, 1, 50, 0), ("1802e", s0, 200, 1)]
    assert got_ev == exp_ev, (hex(code), got_ev, exp_ev)
    assert got_end == ("ret", r1802e & M), (hex(code), got_end)
    n += 1

res = {"cases": n,
       "map": "1->1; -1->2; code>1(signed)->32; else(0 or <=-2)->16",
       "then": "0x9124(0x181A0,1,50,0); tailcall 0x1802E(s0,200,1)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
