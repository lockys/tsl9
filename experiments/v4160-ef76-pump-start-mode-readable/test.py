import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BF10 = 0x2000BF10
BF84 = 0x2000BF84
BF86 = 0x2000BF86
BF88 = 0x2000BF88
BF8C = 0x2000BF8C
AEE9A = 0xee9a; A9124 = 0x9124
CB_EE30 = 0xee30
TBL = {1: 0x1A430, 2: 0x1A454, 3: 0x1A478}
CNT = {1: 17, 2: 17, 3: 53}


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def rh(mem, a):
    return (mem.get(a & M, 0) | (mem.get((a + 1) & M, 0) << 8)) & 0xFFFF


def run_ef76(mode, stop_ret):
    mem = {BF10 & M: 0xAB}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": mode}
    stops = {AEE9A, A9124, DONE}
    pc = 0xef76
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1500)
        guard += 1; assert guard < 15
        if pc == DONE:
            return ("ret",), events, mem
        if pc == AEE9A:
            events.append("stop"); regs["a0"] = stop_ret & M; pc = regs["ra"]
        elif pc == A9124:
            return ("sched", regs["a0"] & M, regs["a1"] & M, regs["a2"] & M, regs["a3"] & M), events, mem
        else:
            raise AssertionError(hex(pc))


random.seed(0xef76)
n = 0
for _ in range(30000):
    mode = random.choice([0, 1, 2, 3, random.randrange(256)])
    stop_ret = random.choice([0, random.randrange(1, 256)])
    term, events, mem = run_ef76(mode, stop_ret)
    assert events == ["stop"], events
    if stop_ret != 0:
        assert term == ("ret",)
        continue
    flag = (mode + 1) & 0xFF
    assert mem.get(BF10 & M) == flag
    if flag in (1, 2, 3):
        assert term == ("sched", CB_EE30, 0, 20, 0), term
        assert rw(mem, BF88) == TBL[flag]
        assert rh(mem, BF86) == CNT[flag]
        assert rh(mem, BF84) == 0
        assert mem.get(BF8C & M) == 0
    else:
        assert term == ("ret",)
    n += 1

res = {"cases": n,
       "0xEF76": "r=0xEE9A(); if r ret; flag=mode+1; [0x2000BF10]=flag; "
                 "flag1->tbl 0x1A430,cnt17; flag2->0x1A454,17; flag3->0x1A478,53; else ret; "
                 "[0x2000BF88]=tbl; [0x2000BF86]=cnt; [0x2000BF84]=0; [0x2000BF8C]=0; "
                 "tail scheduler_add(0xEE30, 0, 20, 0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
