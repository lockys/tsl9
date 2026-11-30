import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BF10 = 0x2000BF10
BF84 = 0x2000BF84
BF8C = 0x2000BF8C
A90B0 = 0x90b0; AEDF2 = 0xedf2
CB_EE30 = 0xee30


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def run_ee9a(active, word0, seq0):
    mem = {BF10 & M: active & 0xff}
    wr(mem, BF84, word0)
    mem[BF8C & M] = seq0 & 0xff
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {A90B0, AEDF2, DONE}
    pc = 0xee9a
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1500)
        guard += 1; assert guard < 15
        if pc == DONE:
            return regs["a0"] & M, events, mem
        if pc == A90B0:
            events.append(("cancel", regs["a0"] & M)); regs["a0"] = 0; pc = regs["ra"]
        elif pc == AEDF2:
            events.append("send"); regs["a0"] = 0; pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))


random.seed(0xee9a)
n = 0
for _ in range(20000):
    active = random.choice([0, random.randrange(1, 256)])
    word0 = random.randrange(1 << 32)
    seq0 = random.randrange(256)
    ret, events, mem = run_ee9a(active, word0, seq0)
    if active == 0:
        assert ret == 0 and events == []
        # nothing cleared
        assert rw(mem, BF84) == word0 and mem.get(BF8C & M) == (seq0 & 0xff)
    else:
        assert ret == 1
        assert events == [("cancel", CB_EE30), "send"], events
        assert mem.get(BF10 & M) == 0
        assert rw(mem, BF84) == 0
        assert mem.get(BF8C & M) == 1
    n += 1

res = {"cases": n,
       "0xEE9A": "if *bd50()==0 ret 0; *bd50()=0; [0x2000BF84]=0; timer_cancel_90b0(0xEE30); "
                 "[0x2000BF8C]=1; send_edf2(); ret 1"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
