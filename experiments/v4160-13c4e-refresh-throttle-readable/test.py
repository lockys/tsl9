import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
TABLE = 0x2000c794; LAST = GP + 340
TS = 0x81b0; STATUS = 0x137c0; SCHED = 0x9124
STOPS = {TS, STATUS, SCHED, DONE}


def read_last(mem):
    return sum(mem.get(LAST + i, 0) << (8 * i) for i in range(4)) & 0xffffffff


def drive(tb, prev, ts_val):
    mem = {}
    for i, b in enumerate(tb):
        mem[TABLE + i] = b
    for i in range(4):
        mem[LAST + i] = (prev >> (8 * i)) & 0xff
    pc, regs = 0x13c4e, {"sp": SP, "gp": GP, "ra": DONE}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return ("none", None), read_last(mem)
        if pc == TS:
            regs = dict(r, a0=ts_val); pc = r["ra"]
        elif pc == STATUS:
            return ("refresh", r["a0"]), read_last(mem)
        elif pc == SCHED:
            return ("sched", r["a0"], r["a1"], r["a2"], r["a3"]), read_last(mem)


def slot_ok(tb, b):
    eid = tb[b + 2] | (tb[b + 3] << 8)
    return eid != 0xFFFE and tb[b + 5] == 1 and tb[b + 4] != 0


random.seed(13310)
n = 0
for _ in range(20000):
    tb = [random.randrange(256) for _ in range(12)]
    for base in (0, 4):
        while (tb[base + 2] | (tb[base + 3] << 8)) == 0xFFFE:
            tb[base + 2] = random.randrange(256)
        if random.random() < 0.5:
            tb[base + 5] = 1; tb[base + 4] = random.randrange(1, 256)
        else:
            tb[base + 5] = random.choice([0, 2, 4]); tb[base + 4] = random.randrange(256)
    prev = random.randrange(1 << 32)
    # bias delta around the 34 boundary
    if random.random() < 0.5:
        ts_val = (prev + random.randint(0, 40)) & 0xffffffff
    else:
        ts_val = random.randrange(1 << 32)
    ev, last = drive(tb, prev, ts_val)

    act = slot_ok(tb, 0) or slot_ok(tb, 4)
    if not act:
        assert ev == ("none", None) and last == prev, (ev, last)
    else:
        delta = (ts_val - prev) & 0xffffffff
        if delta <= 34:
            assert ev == ("sched", STATUS, 0, 35, 0), ev
            assert last == prev            # not updated when deferred
        else:
            assert ev == ("refresh", 0), ev
            assert last == ts_val          # updated on immediate refresh
    n += 1
res = {"cases": n, "throttle_ticks": 34, "defer_delay": 35, "target": "0x137C0"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
