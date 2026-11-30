import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C19160 = 0x19160
STOPS = {C19160, DONE}
P1 = 0x40012400
P2 = 0x40012800


def drive(base):
    mem = {}
    ev = []
    pc, regs = 0x188e2, {"sp": SP, "gp": GP, "ra": DONE, "a0": base}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev
        if pc == C19160:
            ev.append((r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]


def model(base):
    if base == P1:
        return [(512, 1), (512, 0)]
    if base == P2:
        return [(1024, 1), (1024, 0)]
    return []


random.seed(0x188e2 & 0xffff)
n = 0
# exhaustive over the two special bases + many random others
for base in (P1, P2):
    assert drive(base) == model(base), base
    n += 1
for _ in range(20000):
    base = random.choice([P1, P2, random.randrange(1 << 32),
                          0x40012000, 0x40012404, 0x40012801])
    assert drive(base) == model(base), hex(base)
    n += 1

res = {"cases": n,
       "0x40012400": "19160(512,1); 19160(512,0)  (pulse bit 0x200 at 0x4002100C)",
       "0x40012800": "19160(1024,1); 19160(1024,0) (pulse bit 0x400 at 0x4002100C)",
       "other": "no-op"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
