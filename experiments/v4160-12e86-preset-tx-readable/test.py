import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
A = 0x2000c494
FILL, COPY, TX = 0xe048, 0xe04c, 0x9c0a
PADDR = {PROV + 72: FILL, PROV + 76: COPY}
STOPS = set(PADDR.values()) | {TX}

EXPECT = [0] * 256
for off, val in ((0, 0x0B431402), (4, 0x0D450C44), (8, 0x2B0C2C0A), (12, 0x5F1F501E), (16, 0x2A211E20)):
    for j in range(4):
        EXPECT[off + j] = (val >> (8 * j)) & 0xff
EXPECT[255] = 90


def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2")]
        if pc == FILL:
            for j in range(a[2]):
                mem[a[0] + j] = a[1] & 0xff
        elif pc == COPY:
            for j in range(a[2]):
                mem[a[0] + j] = mem.get(a[1] + j, 0)
        elif pc == TX:
            evs.append(("tx", a[0], tuple(mem.get(a[1] + j, 0) for j in range(256))))
        regs = dict(r, a0=0)
        pc = r["ra"]


# deterministic: A starts with garbage to prove the fill+writes produce the exact preset
n = 0
import random
random.seed(109)
for _ in range(20000):
    mem = dict(PADDR)
    mem[GP + 84] = 0
    for i in range(256):
        mem[A + i] = random.randrange(256)
    exp = [("tx", 0x8077900, tuple(EXPECT))]
    evs = drive(0x12e86, {"sp": SP, "gp": GP, "ra": DONE}, mem)
    assert evs == exp, (evs[:1], exp[:1])
    # block A itself should equal the preset
    assert [mem[A + i] for i in range(256)] == EXPECT
    n += 1
res = {"cases": n, "preset_nonzero": sum(1 for x in EXPECT if x)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
