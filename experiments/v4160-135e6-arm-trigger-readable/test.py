import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
TABLE = 0x2000c794
SCHED = 0x9124
CLEAR = 0x1333c
STOPS = {SCHED, DONE}


def model(tb):
    id0 = tb[2] | (tb[3] << 8)
    if id0 != 0xFFFE and tb[5] != 0 and tb[4] != 0:
        return 1
    id1 = tb[6] | (tb[7] << 8)
    if id1 != 0xFFFE and tb[9] != 0 and tb[8] != 0:
        return 1
    return 0


def drive(tb):
    mem = {}
    for i, b in enumerate(tb):
        mem[TABLE + i] = b
    sched = []
    pc, regs = 0x135e6, {"sp": SP, "gp": GP, "ra": DONE}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return r["a0"], sched, mem.get(TABLE, 0)
        if pc == SCHED:
            sched.append((r["a0"], r["a1"], r["a2"], r["a3"]))
            regs = dict(r, a0=1); pc = r["ra"]


random.seed(1356)
n = 0
for _ in range(20000):
    tb = [random.randrange(256) for _ in range(12)]
    # bias to exercise both present and empty ids
    for off in (2, 6):
        if random.random() < 0.4:
            tb[off], tb[off + 1] = 0xFE, 0xFF   # 0xFFFE
    ret, sched, flag = drive(tb)
    exp = model(tb)
    assert ret == exp, (tb, ret, exp)
    if exp:
        assert sched == [(CLEAR, 0, 300, 0)], sched
        assert flag == 1, flag
    else:
        assert sched == [], sched
    n += 1
res = {"cases": n, "schedule": "0x9124(0x1333C, 0, 300, 0)", "flag": "0x2000C794"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
