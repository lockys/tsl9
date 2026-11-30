import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
TABLE = 0x2000c794
SEND = 0x8a56
ARG = 0x20070000
STOPS = {SEND, DONE}


def drive(tb, guard, argbuf):
    mem = {}
    for i, b in enumerate(tb):
        mem[TABLE + i] = b
    mem[TABLE] = guard
    for i, b in enumerate(argbuf):
        mem[ARG + i] = b
    sends = []
    pc, regs = 0x13bd2, {"sp": SP, "gp": GP, "ra": DONE, "a0": ARG}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return sends
        if pc == SEND:
            buf = tuple(mem.get(r["a2"] + j, 0) for j in range(r["a3"]))
            sends.append((r["a0"], r["a1"], r["a3"], r["a2"] - ARG, buf))
            regs = dict(r, a0=0); pc = r["ra"]


random.seed(13210)
n = 0
for _ in range(20000):
    guard = 0 if random.random() < 0.85 else random.randrange(1, 256)
    tb = [random.randrange(256) for _ in range(12)]
    for base in (0, 4):
        while (tb[base + 2] | (tb[base + 3] << 8)) == 0xFFFE:
            tb[base + 2] = random.randrange(256)
        if random.random() < 0.5:
            tb[base + 5] = 4; tb[base + 4] = random.randrange(1, 256)
        else:
            tb[base + 5] = random.choice([0, 1, 3, 5]); tb[base + 4] = random.randrange(256)
    tb[0] = guard  # flag byte overlaps slot0 base; keep consistent
    argbuf = [random.randrange(256) for _ in range(16)]
    got = drive(tb, guard, argbuf)

    exp = []
    if guard == 0:
        for s in range(2):
            b = s * 4
            eid = tb[b + 2] | (tb[b + 3] << 8)
            if eid != 0xFFFE and tb[b + 5] == 4 and tb[b + 4] != 0:
                exp.append((eid, 209, 8, 3, tuple(argbuf[3:11])))
    assert got == exp, (guard, tb, got, exp)
    n += 1
res = {"cases": n, "channel": 209, "len": 8, "buf_at": "arg+3"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
