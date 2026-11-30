import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP84 = GP + 84
BF26 = 0x2000BF26
CONN = 0x20005000
AFAF8 = 0xfaf8; A82A8 = 0x82a8; A12A08 = 0x12a08


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def run_c7aa(a0, conn1, slot):
    mem = {}
    wr(mem, GP84, CONN)
    mem[(CONN + 1) & M] = conn1 & 0xff
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": a0}
    stops = {AFAF8, A82A8, A12A08, DONE}
    pc = 0xc7aa
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 15
        if pc == DONE:
            break
        if pc == AFAF8:
            events.append("faf8"); regs["a0"] = 0; pc = regs["ra"]
        elif pc == A82A8:
            assert regs["a0"] & M == 1 and regs["a1"] & M == 8
            dst = regs["a2"] & M
            for i, b in enumerate(slot):
                mem[(dst + i) & M] = b & 0xff
            events.append("copy"); regs["a0"] = 0; pc = regs["ra"]
        elif pc == A12A08:
            buf = regs["a0"] & M
            events.append(("send", [mem.get((buf + i) & M, 0) for i in range(12)]))
            regs["a0"] = 0; pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))
    return events, mem.get(BF26 & M)


random.seed(0xc7aa)
n = 0
for _ in range(30000):
    a0 = random.choice([0, 1, random.randrange(256)])
    conn1 = random.randrange(256)
    slot = [random.randrange(256) for _ in range(12)]
    if random.random() < 0.3:
        slot[2] = 0
    events, bf26 = run_c7aa(a0, conn1, slot)
    assert bf26 == (a0 & 0xff)
    if a0 != 0:
        exp = []
    elif (conn1 & 4) == 0:
        exp = ["faf8"]
    else:
        exp = ["faf8", "copy"]
        if slot[2] != 0:
            exp.append(("send", slot))
    assert events == exp, (a0, conn1, slot, events, exp)
    n += 1

res = {"cases": n,
       "0xC7AA": "[0x2000BF26]=a0; if a0 ret; faf8(); if (conn[1]&4): slot_copy(1,8,buf); "
                 "if buf[2] send_12a08(buf)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
