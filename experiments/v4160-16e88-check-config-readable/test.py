import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
CHECK = 0x16e0c; SP169 = 0x169dc; IO2 = 0x16a30; ACT = 0x16b50
STOPS = {CHECK, SP169, IO2, ACT, DONE}


def drive(which, check_ret):
    mem = {}
    for i in range(4):
        mem[SP + 12 + i] = (DONE >> (8 * i)) & 0xff
    ev = []
    pc, regs = 0x16e88, {"sp": SP, "gp": GP, "ra": DONE, "a0": which}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return r["a0"], ev
        if pc == CHECK:
            ev.append(("check",)); regs = dict(r, a0=check_ret); pc = r["ra"]
        elif pc == SP169:
            ev.append(("sp", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == IO2:
            ev.append(("io2", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == ACT:
            ev.append(("act", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x16e88 & 0xffff)
n = 0
for _ in range(20000):
    which = random.randrange(1 << 32)
    cr = 0 if random.random() < 0.5 else random.randrange(1, 1 << 32)
    ret, ev = drive(which, cr)
    if cr != 0:
        assert ret == cr and ev == [("check",)], (cr, ev)
    else:
        exp = [("check",), ("sp", which, 128),
               ("io2", which, 42, 0), ("io2", which, 41, 144), ("io2", which, 40, 130),
               ("act", which, 0), ("act", which, 1),
               ("io2", which, 44, 0), ("io2", which, 43, 3)]
        assert ret == 0 and ev == exp, (ev,)
    n += 1
res = {"cases": n, "nonzero": "return check result", "zero": "config sequence -> 0"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
