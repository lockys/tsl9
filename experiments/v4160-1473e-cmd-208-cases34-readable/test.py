import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
SETFLAG = 0x13ba6; BUILD = 0x1475c
TABLE = 0x2000c794
STOPS = {SETFLAG, BUILD, DONE}


def drive(entry, ident, guard):
    mem = {}
    mem[TABLE] = guard
    for i in range(4):
        mem[SP + 188 + i] = (DONE >> (8 * i)) & 0xff
    ev = []
    pc = entry
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a1": 208, "s0": 0x20060000, "s1": ident, "s2": 1}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return ev + [("done",)]
        if pc == SETFLAG:
            ev.append(("setflag", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == BUILD:
            ev.append(("build",)); return ev


random.seed(20834)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 32)
    guard = 0 if random.random() < 0.5 else random.randrange(1, 256)

    ev = drive(0x1473e, ident, guard)
    assert ev == [("setflag", ident, 4), ("done",)], ("case3", ev)

    ev = drive(0x14748, ident, guard)
    if guard == 0:
        assert ev == [("setflag", ident, 3), ("build",)], ("case4", ev)
    else:
        assert ev == [("setflag", ident, 3), ("done",)], ("case4", ev)
    n += 1
res = {"cases": n * 2, "case3": "set_slot_flag 4", "case4": "set_slot_flag 3 + guarded build"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
