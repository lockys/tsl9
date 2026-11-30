import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BUILD, H16CC4, PRESET0, LOAD = 0x128fe, 0x16cc4, 0x1299e, 0x19bf0
STOPS = {BUILD, H16CC4, PRESET0, LOAD}


def sr(x):
    return ("sp", x - SP) if SP - 0x90 <= x <= SP else x


def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2", "a3")]
        if pc == BUILD: evs.append(("build", sr(a[0]), a[1])); return evs
        elif pc == H16CC4: evs.append(("h16cc4", a[0], a[1], a[2], a[3])); return evs
        elif pc == PRESET0: evs.append("preset0"); return evs
        elif pc == LOAD: evs.append(("load", sr(a[0]), a[1], a[2]))
        regs = dict(r, a0=0)
        pc = r["ra"]


random.seed(99)
n = 0
paths = set()
for _ in range(60000):
    # output_select (0x12ABE)
    mem = {GP + 84: 0}
    a0 = random.choice([0, 0, 5, 99]); a1 = random.randrange(1 << 20); a2 = random.randrange(256)
    evs = drive(0x12abe, {"a0": a0, "a1": a1, "a2": a2, "sp": SP, "gp": GP, "ra": DONE}, mem)
    if a0:
        paths.add("sel_alt"); exp = [("h16cc4", a0, a1, a2, 0)]
    else:
        paths.add("sel_build"); exp = [("build", a1, a2)]
    assert evs == exp, ("sel", a0, evs, exp)
    # preset_select (0x12AD0)
    mem = {GP + 84: 0}
    mode = random.choice([0, 1, 2, 3, 7])
    evs = drive(0x12ad0, {"a0": mode, "sp": SP, "gp": GP, "ra": DONE}, mem)
    if mode == 0:
        paths.add("p0"); exp = ["preset0"]
    elif mode == 1:
        paths.add("p1"); exp = [("load", ("sp", -124), 0x19d08, 94), ("build", ("sp", -124), 94)]
    elif mode == 2:
        paths.add("p2"); exp = [("load", ("sp", -124), 0x19d68, 106), ("build", ("sp", -124), 106)]
    else:
        paths.add("pdef"); exp = []
    assert evs == exp, ("preset", mode, evs, exp)
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
