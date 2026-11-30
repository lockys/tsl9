import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
IO = 0x16896; REG = 0x12bc8
REG_A = 0x40010814; REG_B = 0x40010810
STOPS = {IO, REG, DONE}


def rdw(mem, a):
    return sum(mem.get(a + i, 0) << (8 * i) for i in range(4))


def drive(which, param, io_rets):
    mem = {}
    for i in range(4):
        mem[SP + 44 + i] = (DONE >> (8 * i)) & 0xff
    it = iter(io_rets)
    ev = []
    pc, regs = 0x16a7c, {"sp": SP, "gp": GP, "ra": DONE, "a0": which, "a1": param}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=2000)
        if pc == DONE:
            return ev + [("ret",)], mem
        if pc == IO:
            ev.append(("io", r["a0"])); regs = dict(r, a0=next(it)); pc = r["ra"]
        elif pc == REG:
            # a1 = &buf[5] = sp+21; capture the pointed 8 bytes
            rec = tuple(mem.get(r["a1"] + j, 0) for j in range(8))
            ev.append(("reg", r["a0"], r["a1"] - SP, r["a3"], rec)); return ev, mem


random.seed(0x16a7c & 0xffff)
n = 0
for _ in range(20000):
    which = random.choice([1, random.randrange(256)])
    param = random.randrange(1 << 32)
    buf = [random.randrange(256) for _ in range(13)]
    # bias validity
    if random.random() < 0.5:
        buf[1] &= ~24
        buf[4] = (buf[4] & ~15) | random.randrange(1, 9)  # (b4&15)-1 in 0..7
    io_rets = [random.randrange(1 << 32), random.randrange(1 << 32)] + buf
    ev, mem = drive(which, param, io_rets)

    exp = [("io", 3), ("io", param)] + [("io", 0)] * 13
    valid = (buf[1] & 24) == 0 and ((buf[4] & 15) - 1) & 0xff <= 7
    if valid:
        idv = (buf[0] << 3) | (buf[1] >> 5)
        exp.append(("reg", idv, 21 - 48, which, tuple(buf[5:13])))  # buf at (sp-48)+16, buf[5] at sp-27
    else:
        exp.append(("ret",))
    assert ev == exp, (which, valid, ev[-2:], exp[-2:])
    assert rdw(mem, REG_B) == 17
    assert rdw(mem, REG_A) == (16 if which == 1 else 1)
    n += 1
res = {"cases": n, "reads": 13, "valid": "buf[1]&24==0 and (buf[4]&15)-1<=7", "register": "0x12BC8"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
