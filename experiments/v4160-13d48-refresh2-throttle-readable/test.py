import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
TABLE = 0x2000c794; LAST = GP + 344
ARM = 0x135e6; TS = 0x81b0; STATUS = 0x13346; SCHED = 0x9124
STOPS = {ARM, TS, STATUS, SCHED, DONE}


def read_last(mem):
    return sum(mem.get(LAST + i, 0) << (8 * i) for i in range(4)) & 0xffffffff


def drive(tb, prev, ts_val, arm_ret):
    mem = {}
    for i, b in enumerate(tb):
        mem[TABLE + i] = b
    for i in range(4):
        mem[LAST + i] = (prev >> (8 * i)) & 0xff
    armed = []
    pc, regs = 0x13d48, {"sp": SP, "gp": GP, "ra": DONE}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return ("none",), read_last(mem), armed
        if pc == ARM:
            armed.append(True); regs = dict(r, a0=arm_ret); pc = r["ra"]
        elif pc == TS:
            regs = dict(r, a0=ts_val); pc = r["ra"]
        elif pc == STATUS:
            return ("build", r["a0"]), read_last(mem), armed
        elif pc == SCHED:
            return ("sched", r["a0"], r["a1"], r["a2"], r["a3"]), read_last(mem), armed


def slot_action(tb, b):
    eid = tb[b + 2] | (tb[b + 3] << 8)
    return eid != 0xFFFE and tb[b + 5] == 0


random.seed(13348)
n = 0
for _ in range(20000):
    tb = [random.randrange(256) for _ in range(12)]
    for base in (0, 4):
        while (tb[base + 2] | (tb[base + 3] << 8)) == 0xFFFE:
            tb[base + 2] = random.randrange(256)
        tb[base + 5] = random.choice([0, 0, 1, 7])   # bias flag==0
    prev = random.randrange(1 << 32)
    ts_val = (prev + random.randint(0, 40)) & 0xffffffff if random.random() < 0.5 else random.randrange(1 << 32)
    arm_ret = random.randrange(2)
    ev, last, armed = drive(tb, prev, ts_val, arm_ret)

    assert armed == [True], armed   # trigger always armed first
    needs = slot_action(tb, 0) or slot_action(tb, 4)
    if not needs:
        assert ev == ("none",) and last == prev, (ev, last)
    elif arm_ret:
        assert ev == ("sched", STATUS, 0, 100, 0), ev
        assert last == prev
    else:
        delta = (ts_val - prev) & 0xffffffff
        if delta <= 34:
            assert ev == ("sched", STATUS, 0, 35, 0), ev
            assert last == prev
        else:
            assert ev == ("build", 0), ev
            assert last == ts_val
    n += 1
res = {"cases": n, "target": "0x13346", "throttle_ticks": 34, "armed_delay": 100, "defer_delay": 35}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
