import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C18F88 = 0x18f88
DESC = SP - 32 + 4   # &sp[4]
STOPS = {C18F88, DONE}


def rh(mem, a):
    return (mem.get(a, 0) | (mem.get(a + 1, 0) << 8)) & 0xFFFF


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def drive(dst, val, length):
    mem = {}
    ev = []
    pc, regs = 0x9a24, {"sp": SP, "gp": GP, "ra": DONE, "a0": dst, "a1": val, "a2": length}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, mem
        if pc == C18F88:
            ev.append(("18f88", r["a0"], r["a1"], r["a2"])); return ev, mem


random.seed(0x9a24 & 0xffff)
n = 0
for _ in range(20000):
    dst = random.randrange(1 << 32); val = random.randrange(1 << 32); length = random.randrange(1 << 32)
    ev, mem = drive(dst, val, length)
    assert ev == [("18f88", dst, DESC, length)], (dst, val, length, ev)
    # descriptor: {hw@0=val, hw@2=0, word@4=3, word@8=length}
    assert rh(mem, DESC + 0) == (val & 0xFFFF), (val, rh(mem, DESC))
    assert rh(mem, DESC + 2) == 0
    assert rw(mem, DESC + 4) == 3
    assert rw(mem, DESC + 8) == (length & M)
    n += 1

res = {"cases": n,
       "0x09A24": "build 12-byte descriptor {hw:val, hw:0, word:3, word:len} on stack; 0x18F88(dst, &desc, len)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
