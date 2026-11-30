import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P104, P112 = PROV + 104, PROV + 112
P104FN, P112FN = 0x50104, 0x50112
C93EE = 0x93ee
G_PTR = 0x2000BECC   # [base+16] existing pointer (also cleared)
G_OTH = 0x2000BEC8   # second cleared global
PADDR = {P104: P104FN, P112: P112FN}
STOPS = {P104FN, P112FN, C93EE, DONE}


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def drive(count, old):
    mem = dict(PADDR)
    wr(mem, G_PTR, old)
    ev = []
    pc, regs = 0x9410, {"sp": SP, "gp": GP, "ra": DONE, "a0": count}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ("ret", r["a0"] & M), ev, mem
        if pc == P104FN:
            ev.append(("p104", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C93EE:
            ev.append(("93ee",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == P112FN:
            ev.append(("p112", r["a0"])); return ("tailp112",), ev, mem


random.seed(0x9410 & 0xffff)
n = 0
for _ in range(20000):
    count = random.randrange(0, 256)
    old = random.choice([0, random.randrange(1, 1 << 32)])
    end, ev, mem = drive(count, old)
    exp = []
    if old != 0:
        exp += [("p104", old), ("93ee",)]
    exp.append(("p112", (count * 6) & M))
    assert end == ("tailp112",) and ev == exp, (count, old, ev, exp)
    if old != 0:
        assert rw(mem, G_PTR) == 0 and rw(mem, G_OTH) == 0
    n += 1

res = {"cases": n,
       "0x09410": "old=[0x2000BECC]; if old: provider+104(old), [0x2000BECC]=0, [0x2000BEC8]=0, 0x93EE(); tail provider+112(count*6)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
