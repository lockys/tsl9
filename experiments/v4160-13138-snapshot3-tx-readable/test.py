import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
BLOCK = 0x2000c29c
LEN = 112
COPY = 0xe04c; TX = 0x9c0a
PADDR = {PROV + 76: COPY}
STOPS = set(PADDR.values()) | {TX}


def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2")]
        if pc == COPY:
            for j in range(a[2]):
                mem[a[0] + j] = mem.get(a[1] + j, 0)
        elif pc == TX:
            evs.append(("tx", a[0], tuple(mem.get(a[1] + j, 0) for j in range(LEN))))
        regs = dict(r, a0=0)
        pc = r["ra"]


random.seed(138)
n = 0
for _ in range(20000):
    mem = dict(PADDR)
    mem[GP + 84] = 0
    block = [random.randrange(256) for _ in range(LEN)]
    for i, b in enumerate(block):
        mem[BLOCK + i] = b
    exp = [("tx", 0x8077A00, tuple(block))]
    evs = drive(0x13138, {"sp": SP, "gp": GP, "ra": DONE}, mem)
    assert evs == exp, (evs[:1], exp[:1])
    n += 1
res = {"cases": n, "target": "0x8077A00", "len": LEN}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
