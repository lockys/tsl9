import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
REFRESH = 0x13c4e
S8 = 0x2000bef4; SA = 0x2000bef8; SB = 0x2000befa
FRAMEP = 0x20060000
STOPS = {REFRESH, DONE}


def drive_b372(frame, stored):
    mem = {S8: stored}
    for i, b in enumerate(frame):
        mem[FRAMEP + i] = b
    for i in range(4):
        mem[SP + 12 + i] = (DONE >> (8 * i)) & 0xff
    ev = []
    pc, regs = 0xb372, {"sp": SP, "gp": GP, "ra": DONE, "a0": FRAMEP}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return ev + [("ret",)], mem
        if pc == REFRESH:
            ev.append(("refresh",)); return ev, mem


def rdh(mem, a):
    return mem.get(a, 0) | (mem.get(a + 1, 0) << 8)


def drive_b390(frame, sa, sb):
    mem = {SA: sa & 0xff, SA + 1: (sa >> 8) & 0xff, SB: sb & 0xff, SB + 1: (sb >> 8) & 0xff}
    for i, b in enumerate(frame):
        mem[FRAMEP + i] = b
    for i in range(4):
        mem[SP + 12 + i] = (DONE >> (8 * i)) & 0xff
    ev = []
    pc, regs = 0xb390, {"sp": SP, "gp": GP, "ra": DONE, "a0": FRAMEP}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return ev + [("ret",)], mem
        if pc == REFRESH:
            ev.append(("refresh",)); return ev, mem


random.seed(0xb372 & 0xffff)
n = 0
for _ in range(20000):
    frame = [random.randrange(256) for _ in range(16)]
    stored = frame[8] if random.random() < 0.5 else random.randrange(256)
    ev, mem = drive_b372(frame, stored)
    if frame[8] == stored:
        assert ev == [("ret",)] and mem[S8] == stored, ("b372", ev)
    else:
        assert ev == [("refresh",)] and mem[S8] == frame[8], ("b372", ev)

    a = ((frame[4] & 7) << 8) | frame[3]
    b = ((frame[8] & 3) << 8) | frame[7]
    sa = a if random.random() < 0.5 else random.randrange(1 << 11)
    sb = b if random.random() < 0.5 else random.randrange(1 << 11)
    ev, mem = drive_b390(frame, sa, sb)
    if a == sa and b == sb:
        assert ev == [("ret",)], ("b390", sa, sb, ev)
        assert rdh(mem, SA) == sa and rdh(mem, SB) == sb
    else:
        assert ev == [("refresh",)], ("b390", a, b, sa, sb, ev)
        assert rdh(mem, SA) == a and rdh(mem, SB) == b
    n += 1
res = {"cases": n * 2, "b372": "frame[8] @0x2000BEF4", "b390": "A,B @0x2000BEF8/A"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
