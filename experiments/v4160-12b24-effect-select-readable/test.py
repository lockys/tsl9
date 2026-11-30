import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
RESET, CLEAR, MCLR, PRESET0, H16DD4, BUILD = 0x1070a, 0x129c4, 0x12aa0, 0x1299e, 0x16dd4, 0x128fe
IMG = (here.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
ROMT = 0x1a680
STOPS = {RESET, CLEAR, MCLR, PRESET0, H16DD4, BUILD}


def le(v, n):
    return tuple((v >> (8 * j)) & 0xff for j in range(n))


def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1")]
        if pc == RESET: evs.append("reset")
        elif pc == CLEAR: evs.append("clear14")
        elif pc == MCLR: evs.append(("mclr", a[0]))
        elif pc == PRESET0: evs.append("preset0")
        elif pc == H16DD4: evs.append(("h16dd4", a[0]))
        elif pc == BUILD: evs.append(("build", tuple(mem.get(a[0] + j, 0) for j in range(a[1])), a[1])); return evs
        regs = dict(r, a0=0)
        pc = r["ra"]


random.seed(100)
n = 0
paths = set()
for _ in range(80000):
    mem = {}
    mem[GP + 84] = 0
    for i in range(68):
        mem[ROMT + i] = IMG[ROMT - 0x8000 + i]
    cfg = [random.randrange(256) for _ in range(16)]
    for i, b in enumerate(cfg):
        mem[GP + 112 + i] = b
    mode = random.choice([0, 1, 2, 3, 4, 5, 6, 7, 20])
    pre = ["reset", "clear14", ("mclr", 1), ("mclr", 2)]
    exp = list(pre)
    if mode > 6:
        paths.add("default")
    elif mode == 0:
        paths.add("m0"); exp.append(("build", le((0x3e90 << 12) + 820, 4), 4))
    elif mode == 1:
        paths.add("m1"); exp += ["preset0", ("h16dd4", 1), ("h16dd4", 2)]
    elif mode in (2, 3):
        paths.add("m23"); exp.append(("build", le((0x21c0 << 12) + 169, 4), 4))
    elif mode == 4:
        paths.add("m4"); exp.append(("build", tuple(cfg[0:4] + cfg[4:6]), 6))
    elif mode == 5:
        paths.add("m5"); exp.append(("build", tuple(cfg[8:12] + cfg[12:14]), 6))
    else:
        paths.add("m6"); exp.append(("build", le((0x4980 << 12) + 169, 4), 4))
    evs = drive(0x12b24, {"a0": mode, "sp": SP, "gp": GP, "ra": DONE}, mem)
    assert evs == exp, (mode, evs, exp)
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
