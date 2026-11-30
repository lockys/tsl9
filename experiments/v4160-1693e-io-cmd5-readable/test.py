import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
IO = 0x16896
REG_A = 0x40010814; REG_B = 0x40010810
STOPS = {IO, DONE}


def rdw(mem, a):
    return sum(mem.get(a + i, 0) << (8 * i) for i in range(4))


def drive(which, p1, p2, p3):
    mem = {}
    for i in range(4):
        mem[SP + 28 + i] = (DONE >> (8 * i)) & 0xff
    ev = []
    pc, regs = 0x1693e, {"sp": SP, "gp": GP, "ra": DONE, "a0": which, "a1": p1, "a2": p2, "a3": p3}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, mem
        if pc == IO:
            ev.append(r["a0"]); regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x1693e & 0xffff)
n = 0
for _ in range(20000):
    which = random.randrange(256)
    p1, p2, p3 = (random.randrange(1 << 32) for _ in range(3))
    ev, mem = drive(which, p1, p2, p3)
    assert ev == [5, p1, p2, p3], (which, ev)
    assert rdw(mem, REG_B) == 17
    if which & 2:
        assert rdw(mem, REG_A) == 1
    elif which & 1:
        assert rdw(mem, REG_A) == 16
    n += 1
res = {"cases": n, "seq": "io(5, p1, p2, p3)", "reg_b": 17}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
