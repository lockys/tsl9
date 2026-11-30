import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
IO = 0x16896
REG_A = 0x40010814; REG_B = 0x40010810
BUFP = 0x20050000
STOPS = {IO, DONE}


def rdw(mem, a):
    return sum(mem.get(a + i, 0) << (8 * i) for i in range(4))


def drive(which, param, buf):
    mem = {}
    for i, b in enumerate(buf):
        mem[BUFP + i] = b
    for i in range(4):
        mem[SP + 28 + i] = (DONE >> (8 * i)) & 0xff
    ev = []
    pc, regs = 0x168de, {"sp": SP, "gp": GP, "ra": DONE,
                         "a0": which, "a1": param, "a2": BUFP, "a3": len(buf)}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=4000)
        if pc == DONE:
            return ev, mem
        if pc == IO:
            ev.append(r["a0"]); regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x168de & 0xffff)
n = 0
for _ in range(20000):
    which = random.randrange(256)
    param = random.randrange(1 << 32)
    blen = random.randrange(0, 20)
    buf = [random.randrange(256) for _ in range(blen)]
    ev, mem = drive(which, param, buf)
    exp = [2, param] + buf
    assert ev == exp, (which, blen, ev, exp)
    assert rdw(mem, REG_B) == 17
    if which & 2:
        assert rdw(mem, REG_A) == 1
    elif which & 1:
        assert rdw(mem, REG_A) == 16
    n += 1
res = {"cases": n, "seq": "io(2), io(param), io(buf[0..len])", "reg_b": 17}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
