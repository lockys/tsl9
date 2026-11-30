import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; PROV = 0x40000; SP = 0x30000000
BFE0, BFC8, BFC9, BFD3 = 0x2000bfe0, 0x2000bfc8, 0x2000bfc9, 0x2000bfd3
SCAN, WRAP, P88 = 0x10dcc, 0x11252, 0xe058
PADDR = {PROV + 88: P88}
STOPS = set(PADDR.values()) | {SCAN, WRAP}


def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=1000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2")]
        if pc == SCAN: evs.append(("scan",))
        elif pc == WRAP: evs.append(("wrap",))
        else: evs.append(("p88", a[0], a[1], a[2]))
        regs = dict(r, a0=0)
        pc = r["ra"]


random.seed(89)
n = 0
paths = set()
for _ in range(100000):
    mem = dict(PADDR)
    for a in (BFE0, BFC8, BFC9, BFD3):
        mem[a] = random.randrange(256)
    which = random.choice(["busy", "reset"])
    exp = []
    if which == "busy":
        a0 = random.choice([0, 1, 5]); busy = random.randrange(256)
        mem[BFE0] = random.randrange(256)
        if a0:
            paths.add("busy_scan"); exp.append(("scan",))
        else:
            paths.add("busy_wrap"); exp.append(("wrap",))
        evs = drive(0x1264e, {"a0": a0, "a1": busy, "sp": SP, "gp": GP, "ra": DONE}, mem)
        assert mem[BFE0] == busy
    else:
        paths.add("reset")
        hb = mem[BFC8]
        exp += [("scan",), ("p88", hb, 4, 0x7d00)]
        evs = drive(0x12660, {"sp": SP, "gp": GP, "ra": DONE}, mem)
        assert mem[BFE0] == 1 and mem[BFC9] == 1 and mem[BFD3] == 0
    assert evs == exp, (which, evs, exp)
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
