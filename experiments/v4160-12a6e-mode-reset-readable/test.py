import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
RESET, PROC, ALT1, CLEAR, ALT2 = 0x1070a, 0x18ba2, 0x16c72, 0x129c4, 0x16dac
STOPS = {RESET, PROC, ALT1, CLEAR, ALT2}


def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return evs
        a0 = r["a0"]
        if pc == RESET: evs.append("reset")
        elif pc == PROC: evs.append(("proc", tuple(mem.get(a0 + j, 0) for j in range(20)))); return evs
        elif pc == ALT1: evs.append("alt16c72"); return evs
        elif pc == CLEAR: evs.append("clear14"); return evs
        elif pc == ALT2: evs.append("alt16dac"); return evs
        regs = dict(r, a0=0)
        pc = r["ra"]


ENTRY = tuple([0] * 12 + [1, 0, 0, 0] + [1, 0, 0, 0])
random.seed(98)
n = 0
paths = set()
for _ in range(60000):
    flag = random.choice([0, 0, 1, 7])
    # mode_set (0x12A6E)
    mem = {GP + 84: 0}
    evs = drive(0x12a6e, {"a0": flag, "sp": SP, "gp": GP, "ra": DONE}, mem)
    if flag:
        paths.add("set_alt"); exp = ["reset", "alt16c72"]
    else:
        paths.add("set_enable"); exp = ["reset", ("proc", ENTRY)]
    assert evs == exp, ("set", flag, evs, exp)
    # mode_clear (0x12AA0)
    mem = {GP + 84: 0}
    evs = drive(0x12aa0, {"a0": flag, "sp": SP, "gp": GP, "ra": DONE}, mem)
    if flag:
        paths.add("clr_alt"); exp = ["reset", "alt16dac"]
    else:
        paths.add("clr_clear"); exp = ["reset", "clear14"]
    assert evs == exp, ("clr", flag, evs, exp)
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
