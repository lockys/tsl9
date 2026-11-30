import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C828C = 0x828c; CD052 = 0xd052; C8202 = 0x8202; C167A6 = 0x167a6
STOPS = {C828C, CD052, C8202, C167A6, DONE}


def drive(x, r828c, rd052, r8202):
    mem = {}
    ev = []
    pc, regs = 0x1040e, {"sp": SP, "gp": GP, "ra": DONE, "a0": x}
    rets = {C828C: r828c, CD052: rd052, C8202: r8202}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ("ret",), ev
        if pc == C167A6:
            ev.append(("167a6", r["a0"])); return ("tail167a6",), ev
        name = {C828C: "828c", CD052: "d052", C8202: "8202"}[pc]
        ev.append((name,)); regs = dict(r, a0=rets[pc]); pc = r["ra"]


def model(x, r828c, rd052, r8202):
    ev = [("828c",)]
    if (r828c & M) == 0:
        return ("ret",), ev
    ev.append(("d052",))
    if (rd052 & M) != 4:
        return ("ret",), ev
    ev.append(("8202",))
    if (r8202 & M) != 0:
        return ("ret",), ev
    ev.append(("167a6", x & M))
    return ("tail167a6",), ev


random.seed(0x1040e & 0xffff)
n = 0
for _ in range(20000):
    x = random.randrange(1 << 32)
    r828c = random.choice([0, random.randrange(1, 1 << 32)])
    rd052 = random.choice([4, 0, random.randrange(1 << 32)])
    r8202 = random.choice([0, random.randrange(1, 1 << 32)])
    ge, gev = drive(x, r828c, rd052, r8202)
    ee, eev = model(x, r828c, rd052, r8202)
    assert ge == ee and gev == eev, (x, r828c, rd052, r8202, gev, eev)
    n += 1

res = {"cases": n,
       "guard": "if 0x828C()!=0 && 0xD052()==4 && 0x8202()==0: tailcall 0x167A6(arg); else return"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
