import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BF8C = 0x2000BF8C
BF8D = 0x2000BF8D
BF8E = 0x2000BF8E
BF11 = 0x2000BF11
AEDF2 = 0xedf2; ABD46 = 0xbd46; A9124 = 0x9124


def run_eee0(a0, bf8c, bf8d, bf8e):
    mem = {BF8C & M: bf8c & 0xff, BF8D & M: bf8d & 0xff, BF8E & M: bf8e & 0xff, BF11 & M: 0xAB}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": a0}
    stops = {AEDF2, ABD46, A9124, DONE}
    pc = 0xeee0
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1500)
        guard += 1; assert guard < 20
        if pc == DONE:
            events.append(("ret",)); break
        if pc == AEDF2:
            events.append("send"); regs["a0"] = 0; pc = regs["ra"]
        elif pc == ABD46:
            # native-ish stub: return &BF11 so the caller's store lands there
            regs["a0"] = BF11; pc = regs["ra"]
        elif pc == A9124:
            ev = ("sched", regs["a0"] & M, regs["a1"] & M, regs["a2"] & M, regs["a3"] & M)
            events.append(ev)
            # first 0x9124 is a normal call (returns); the second is a tail (terminal)
            if len([e for e in events if isinstance(e, tuple) and e[0] == "sched"]) == 1:
                regs["a0"] = 0; pc = regs["ra"]
            else:
                break
        else:
            raise AssertionError(hex(pc))
    return events, mem


def model(a0, bf8c, bf8d, bf8e):
    if a0 != 0:
        return [("ret",)], {BF11: 0}
    d = bf8d & 0xff
    s0 = 11 if d != 0 else 50
    c = (bf8e - 1) & 0xFF
    first = ("sched", 0xedf2, 0, s0, 0)
    if c != 0:
        delay = 100 if d != 0 else 200
        second = ("sched", 0xeee0, 0, delay, 0)
    else:
        second = ("sched", 0xeee0, 0, s0, 1)
    return ["send", first, second], {BF8C: 0, BF8E: c}


random.seed(0xeee0)
n = 0
for _ in range(40000):
    a0 = random.choice([0, 1, random.randrange(256)])
    bf8c = random.randrange(256)
    bf8d = random.choice([0, random.randrange(1, 256)])
    bf8e = random.choice([0, 1, 2, random.randrange(256)])
    events, mem = run_eee0(a0, bf8c, bf8d, bf8e)
    exp_events, exp_mem = model(a0, bf8c, bf8d, bf8e)
    assert events == exp_events, (a0, bf8c, bf8d, bf8e, events, exp_events)
    if a0 != 0:
        assert mem.get(BF11 & M) == 0
    else:
        assert mem.get(BF8C & M) == 0
        assert mem.get(BF8E & M) == ((bf8e - 1) & 0xFF)
    n += 1

res = {"cases": n,
       "0xEEE0": "if a0!=0: [0x2000BF11]=0 (bd46), ret; else [0x2000BF8C]=0; send_edf2(); "
                 "s0 = [0x2000BF8D]?11:50; sched(0xEDF2,0,s0,0); c=([0x2000BF8E]-1)&0xFF; [0x2000BF8E]=c; "
                 "if c: tail sched(0xEEE0,0,[0x2000BF8D]?100:200,0) else tail sched(0xEEE0,0,s0,1)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
