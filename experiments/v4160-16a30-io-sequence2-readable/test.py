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


def drive(which, a1, a2, io_rets):
    mem = {}
    for i in range(4):
        mem[SP + 28 + i] = (DONE >> (8 * i)) & 0xff
    it = iter(io_rets)
    ev = []
    pc, regs = 0x16a30, {"sp": SP, "gp": GP, "ra": DONE, "a0": which, "a1": a1, "a2": a2}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return r["a0"], ev, mem
        if pc == IO:
            ev.append(("io", r["a0"])); regs = dict(r, a0=next(it)); pc = r["ra"]


random.seed(0x16a30 & 0xffff)
n = 0
for _ in range(20000):
    which = random.randrange(256)
    a1 = random.randrange(1 << 32); a2 = random.randrange(1 << 32)
    io_rets = [random.randrange(1 << 32) for _ in range(3)]
    ret, ev, mem = drive(which, a1, a2, io_rets)
    assert ev == [("io", 2), ("io", a1), ("io", a2)], ev
    assert ret == io_rets[2]
    assert rdw(mem, REG_B) == 17
    if which & 2:
        assert rdw(mem, REG_A) == 1
    elif which & 1:
        assert rdw(mem, REG_A) == 16
    n += 1
res = {"cases": n, "io": "0x16896(2,a1,a2)", "reg_a": "0x40010814", "reg_b": "0x40010810"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
