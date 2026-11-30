import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C1552A = 0x1552a; C1802E = 0x1802e
STOPS = {C1552A, C1802E, DONE}


def drive(entry, a0, r1802e):
    mem = {}
    ev = []
    pc, regs = entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": a0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ("ret", r["a0"] & M), ev
        if pc == C1552A:
            ev.append(("1552a", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C1802E:
            ev.append(("1802e", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=r1802e); pc = r["ra"]


random.seed(0x180f0 & 0xffff)
n = 0
for _ in range(20000):
    x = random.randrange(1 << 32)
    r = random.randrange(1 << 32)

    # 0x180F0(x): 0x1552A(0); tailcall 0x1802E(x, 200, 1)
    end, ev = drive(0x180f0, x, r)
    assert ev == [("1552a", 0), ("1802e", x, 200, 1)] and end == ("ret", r & M), (hex(x), ev, end)

    # 0x18110(): tailcall 0x1802E(0, 3, 1)
    end2, ev2 = drive(0x18110, random.randrange(1 << 32), r)
    assert ev2 == [("1802e", 0, 3, 1)] and end2 == ("ret", r & M), (ev2, end2)
    n += 1

res = {"cases": n,
       "0x180F0": "0x1552A(0); tailcall 0x1802E(arg, 200, 1)",
       "0x18110": "tailcall 0x1802E(0, 3, 1)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
