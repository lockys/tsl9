import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP84 = GP + 84
BF8C = 0x2000BF8C
CONN = 0x20005000
A9124 = 0x9124; A90B0 = 0x90b0; AEDF2 = 0xedf2
CB_EDF2 = 0xedf2


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def run_f058(a0, conn3):
    mem = {}
    wr(mem, GP84, CONN)
    mem[(CONN + 3) & M] = conn3 & 0xff
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": a0}
    stops = {A9124, A90B0, AEDF2, DONE}
    pc = 0xf058
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 15
        if pc == DONE:
            events.append(("ret",)); break
        if pc == A9124:
            events.append(("sched", regs["a0"] & M, regs["a1"] & M, regs["a2"] & M, regs["a3"] & M))
            break
        if pc == A90B0:
            events.append(("cancel", regs["a0"] & M)); regs["a0"] = 0; pc = regs["ra"]
        elif pc == AEDF2:
            events.append("send"); break
        else:
            raise AssertionError(hex(pc))
    return events, mem


def model(a0, conn3):
    if a0 != 0:
        hi = (conn3 >> 6) & 3
        delay = 25 if hi == 1 else (40 if hi == 3 else 32)
        return [("sched", CB_EDF2, 1, delay, 0)], None
    return [("cancel", CB_EDF2), "send"], 1


random.seed(0xf058)
n = 0
for _ in range(30000):
    a0 = random.choice([0, 1, random.randrange(256)])
    conn3 = random.randrange(256)
    events, mem = run_f058(a0, conn3)
    exp_events, exp_seq = model(a0, conn3)
    assert events == exp_events, (a0, conn3, events, exp_events)
    if a0 == 0:
        assert mem.get(BF8C & M) == 1
    n += 1

res = {"cases": n,
       "0xF058": "if a0: hi=conn[3]>>6; delay=hi==1?25:hi==3?40:32; tail sched(0xEDF2,1,delay,0); "
                 "else: timer_cancel(0xEDF2); [0x2000BF8C]=1; tail send_edf2()"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
