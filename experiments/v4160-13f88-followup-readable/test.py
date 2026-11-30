import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
TABLE = 0x2000c794
SENDBYTE = 0x13f66; FINISH = 0x94ee; FN = 0x9508
STOPS = {SENDBYTE, FINISH, DONE}


def drive(tb):
    mem = {}
    for i, b in enumerate(tb):
        mem[TABLE + i] = b
    events = []
    pc, regs = 0x13f88, {"sp": SP, "gp": GP, "ra": DONE}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return events + [("return",)]
        if pc == SENDBYTE:
            events.append(("sendbyte", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == FINISH:
            events.append(("finish", r["a0"], r["a1"], r["a2"])); return events


random.seed(13888)
n = 0
for _ in range(20000):
    tb = [random.randrange(256) for _ in range(12)]
    for base in (0, 4):
        while (tb[base + 2] | (tb[base + 3] << 8)) == 0xFFFE:
            tb[base + 2] = random.randrange(256)
        if random.random() < 0.5:
            tb[base + 5] = 0; tb[base + 4] = random.randrange(1, 256)
        else:
            tb[base + 5] = random.choice([1, 2]); tb[base + 4] = random.randrange(256)
    ev = drive(tb)
    exp = []
    for s in range(2):
        b = s * 4
        eid = tb[b + 2] | (tb[b + 3] << 8)
        if eid != 0xFFFE and tb[b + 5] == 0 and tb[b + 4] != 0:
            exp.append(("sendbyte", eid, 175, 2))
    exp.append(("finish", FN, 0, 1))
    assert ev == exp, (tb, ev, exp)
    n += 1
res = {"cases": n, "channel": 175, "byte": 2, "finish": "0x94EE(0x9508,0,1)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
