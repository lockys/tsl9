import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BF84 = 0x2000BF84   # pulse index
BF86 = 0x2000BF86   # pulse count
BF88 = 0x2000BF88   # delay table pointer
BF10 = 0x2000BF10   # active flag (returned by 0xBD50)
AEDF2 = 0xedf2; A9124 = 0x9124
TBL = 0x20012000


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def wh(mem, a, v):
    mem[a & M] = v & 0xff
    mem[(a + 1) & M] = (v >> 8) & 0xff


def rh(mem, a):
    return (mem.get(a & M, 0) | (mem.get((a + 1) & M, 0) << 8)) & 0xFFFF


def run_ee30(A, B, delays):
    mem = {}
    wh(mem, BF84, A)
    wh(mem, BF86, B)
    wr(mem, BF88, TBL)              # delay table pointer
    mem[BF10 & M] = 0xAB            # active flag preset
    for i, d in enumerate(delays):
        wh(mem, TBL + 2 * i, d)
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {AEDF2, A9124, DONE}
    pc = 0xee30
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=2000)
        guard += 1; assert guard < 20
        if pc == DONE:
            break
        if pc == AEDF2:
            events.append("send"); regs["a0"] = 0; pc = regs["ra"]
        elif pc == A9124:
            events.append(("sched", regs["a0"] & M, regs["a1"] & M, regs["a2"] & M, regs["a3"] & M))
            regs["a0"] = 0; pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))
    return events, rh(mem, BF84), rh(mem, BF86), mem.get(BF10 & M, None)


random.seed(0xee30)
n = 0
for _ in range(30000):
    B = random.randrange(0, 20)
    A = random.choice([random.randrange(0, 20), B, B - 1 if B > 0 else 0, B + 1, random.randrange(0x10000)])
    delays = [random.randrange(0x10000) for _ in range(max(A % 20 + 2, 25))]
    events, bf84, bf86, bf10 = run_ee30(A, B, delays)
    exp_ev = ["send"]
    if A >= B:
        exp_ev.append(None)  # placeholder removed below
        exp_ev = ["send"]
        exp_bf86 = 0
        exp_bf10 = 0
    else:
        exp_ev = ["send", ("sched", 0xee30, 0, delays[A] & 0xFFFF, 0)]
        exp_bf86 = B
        exp_bf10 = 0xAB
    assert events == exp_ev, (A, B, events, exp_ev)
    assert bf84 == ((A + 1) & 0xFFFF)
    assert bf86 == exp_bf86, (A, B, bf86, exp_bf86)
    assert bf10 == exp_bf10, (A, B, bf10, exp_bf10)
    n += 1

res = {"cases": n,
       "0xEE30": "send_edf2(); A=[0x2000BF84]; B=[0x2000BF86]; if A>=B: [0x2000BF86]=0, "
                 "[0x2000BF10]=0; else: delay=((u16*)[0x2000BF88])[A], scheduler_add(0xEE30,0,delay,0); "
                 "[0x2000BF84]=(u16)(A+1)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
