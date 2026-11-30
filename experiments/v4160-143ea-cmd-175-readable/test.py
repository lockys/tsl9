import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
REG = 0x90b0; QUERY = 0x9334; REL = 0x9ef0; SNAP = 0x13138; POST = 0x820c
SENDBYTE = 0x13f66; FOLLOWUP = 0x13f88
FRAMEP = 0x20060000; RECP = 0x20030000
STOPS = {REG, QUERY, REL, SNAP, POST, SENDBYTE, DONE}


def drive(ident, frame, val, rec, query_ret):
    mem = {}
    for i, b in enumerate(frame):
        mem[FRAMEP + i] = b
    for i, b in enumerate(rec):
        mem[RECP + i] = b
    mem[GP + 84] = RECP
    for i in range(4):
        mem[SP + 188 + i] = (DONE >> (8 * i)) & 0xff
    events = []
    pc = 0x143ea
    regs = {"sp": SP, "gp": GP, "ra": DONE, "s0": FRAMEP, "s1": ident, "s2": val}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=800)
        if pc == DONE:
            events.append(("done",)); return events, mem
        if pc == REG:
            events.append(("register", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == QUERY:
            events.append(("query",)); regs = dict(r, a0=query_ret); pc = r["ra"]
        elif pc == REL:
            events.append(("release",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SNAP:
            events.append(("transmit",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == POST:
            events.append(("post", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SENDBYTE:
            events.append(("sendbyte", r["a0"], r["a1"], r["a2"])); return events, mem


random.seed(175175)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 32)
    val = 2 if random.random() < 0.8 else random.choice([0, 1, 3])
    frame = [random.randrange(256) for _ in range(8)]
    rec = [random.randrange(256) for _ in range(112)]
    want = (frame[0] << 8) | frame[1]
    # bias query to match frequently
    query_ret = want if random.random() < 0.5 else random.randrange(1 << 32)
    ev, mem = drive(ident, frame, val, rec, query_ret)

    if val != 2:
        exp = [("done",)]
    else:
        exp = [("register", FOLLOWUP), ("query",)]
        match = (query_ret == want)
        if match:
            exp.append(("release",))
            if rec[4] & 8:
                exp.append(("transmit",))
            exp.append(("post", 0))
        exp.append(("sendbyte", ident, 175, 1 if match else 0))
    assert ev == exp, (val, query_ret, want, ev, exp)
    if val == 2 and query_ret == want and (rec[4] & 8):
        assert mem[RECP + 4] == (rec[4] & ~8)
    n += 1
res = {"cases": n, "requires_val": 2, "want": "frame[0..1] BE", "query": "0x9334"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
