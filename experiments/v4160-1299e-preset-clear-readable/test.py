import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
LOAD, BUILD, PROC = 0x19bf0, 0x128fe, 0x18ba2
STOPS = {LOAD, BUILD, PROC}


def sr(x):
    return ("sp", x - SP) if SP - 0x80 <= x <= SP else x


def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=6000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2")]
        if pc == LOAD: evs.append(("load", sr(a[0]), a[1], a[2]))
        elif pc == BUILD: evs.append(("build", sr(a[0]), a[1]))
        else: evs.append(("proc", tuple(mem.get(a[0] + j, 0) for j in range(20))))
        regs = dict(r, a0=0)
        pc = r["ra"]


n = 0
# preset_load_process (0x1299E)
mem = {}
mem[GP + 84] = 0
evs = drive(0x1299e, {"sp": SP, "gp": GP, "ra": DONE}, mem)
assert evs == [("load", ("sp", -112), 0x19ca8, 96), ("build", ("sp", -112), 96)], evs
n += 1

# clear_14 (0x129C4)
mem = {}
evs = drive(0x129c4, {"sp": SP, "gp": GP, "ra": DONE}, mem)
exp = []
for i in range(14):
    exp.append(("proc", tuple([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, i, 1, 0, 0, 0, 0, 1, 0, 0, 0])))
assert evs == exp, (evs[:2], exp[:2])
n += 1

res = {"functions_checked": n, "preset_load_process": "ok", "clear_14": "ok"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
