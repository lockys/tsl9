import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C1 = 0x18e98; C2 = 0x18ec4; C3 = 0x18ef2; C4 = 0x18eb6; C5 = 0x19764
STOPS = {C1, C2, C3, C4, C5, DONE}


def drive(a0, a1, a2):
    mem = {}
    ev = []
    pc, regs = 0x197be, {"sp": SP, "gp": GP, "ra": DONE, "a0": a0, "a1": a1, "a2": a2}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return r["a0"], ev
        if pc == C1:
            ev.append(("c1", r["a0"], r["a1"])); regs = dict(r, a0=random.randrange(1 << 32)); pc = r["ra"]
        elif pc == C2:
            ev.append(("c2", r["a0"])); regs = dict(r, a0=random.randrange(1 << 32)); pc = r["ra"]
        elif pc == C3:
            ev.append(("c3", r["a0"], r["a1"])); regs = dict(r, a0=random.randrange(1 << 32)); pc = r["ra"]
        elif pc == C4:
            ev.append(("c4",)); regs = dict(r, a0=random.randrange(1 << 32)); pc = r["ra"]
        elif pc == C5:
            ev.append(("c5", r["a0"])); regs = dict(r, a0=random.randrange(1 << 32)); pc = r["ra"]


random.seed(0x197be & 0xffff)
n = 0
for _ in range(20000):
    a0 = random.randrange(1 << 32)
    a1 = random.randrange(1 << 32)
    a2 = random.randrange(1 << 32)
    ret, ev = drive(a0, a1, a2)
    exp = [("c1", a0, a1), ("c2", a0), ("c3", a0, a2), ("c4",), ("c5", 1)]
    assert ret == 0 and ev == exp, (a0, a1, a2, ev)
    n += 1

res = {"cases": n, "seq": "0x18e98(a0,a1); 0x18ec4(a0); 0x18ef2(a0,a2); 0x18eb6(); 0x19764(1) -> 0"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
