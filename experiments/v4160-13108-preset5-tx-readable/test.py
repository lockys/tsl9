import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
A = 0x2000c40c
LEN = 133
FILL, COPY, TX = 0xe048, 0xe04c, 0x9c0a
PADDR = {PROV + 72: FILL, PROV + 76: COPY}
STOPS = set(PADDR.values()) | {TX}

EXPECT = [0] * LEN
EXPECT[132] = 90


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
            evs.append(("tx", a[0], tuple(mem.get(a[1] + j, 0) for j in range(LEN))))
        regs = dict(r, a0=0)
        pc = r["ra"]


random.seed(133)
n = 0
for _ in range(20000):
    mem = dict(PADDR)
    mem[GP + 84] = 0
    for i in range(LEN):
        mem[A + i] = random.randrange(256)
    exp = [("tx", 0x8077500, tuple(EXPECT))]
    evs = drive(0x13108, {"sp": SP, "gp": GP, "ra": DONE}, mem)
    assert evs == exp, (evs[:1], exp[:1])
    assert [mem[A + i] for i in range(LEN)] == EXPECT
    n += 1
res = {"cases": n, "target": "0x8077500", "len": LEN}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
