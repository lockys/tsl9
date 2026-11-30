import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP166 = GP + 166
PROV = 0x40000
P72 = PROV + 72; P128 = PROV + 128
S72 = 0xC0072; S128 = 0xC0128
A9250 = 0x9250; A8180 = 0x8180
TABLE = 0x2000BE08
FIRE = 0x901A


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


# --- 0x9008 : two-call init wrapper ---
random.seed(0x9008)
n = 0
for _ in range(5000):
    mem = {}
    regs = {"sp": SP, "gp": GP, "ra": DONE}
    stops = {A9250, A8180, DONE}
    pc = 0x9008
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 10
        if pc == DONE:
            break
        events.append(pc)
        regs["a0"] = random.randrange(1 << 32)
        pc = regs["ra"]
    assert events == [A9250, A8180], events
    assert regs["a0"] & M == 0, regs["a0"]
    n += 1

# --- 0x907A : timer subsystem init ---
random.seed(0x907a)
for _ in range(5000):
    mem = {}
    wr(mem, P72, S72); wr(mem, P128, S128)
    regs = {"sp": SP, "gp": GP, "ra": DONE}
    stops = {S72, S128, DONE}
    pc = 0x907a
    events = []
    handle = random.randrange(1 << 32)
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 10
        if pc == DONE:
            break
        if pc == S72:
            events.append(("fill", regs["a0"] & M, regs["a1"] & M, regs["a2"] & M))
            regs["a0"] = 0
        elif pc == S128:
            events.append(("reg", regs["a0"] & M))
            regs["a0"] = handle
        pc = regs["ra"]
    assert events == [("fill", TABLE, 0, 180), ("reg", FIRE)], events
    assert mem.get(GP166 & M, 0) == (handle & 0xff), (handle, mem.get(GP166 & M))
    n += 1

res = {"cases": n,
       "0x9008": "sub_9250(); sub_8180(); return 0",
       "0x907A": "provider+72(0x2000BE08, 0, 180); gp[166] = provider+128(&0x901A)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
