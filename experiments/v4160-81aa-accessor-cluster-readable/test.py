import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP167 = GP + 167
BED5 = 0x2000BED5
BEEA = 0x2000BEEA
P124 = 0x40000 + 124
S124 = 0xC0124


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def call_simple(entry, mem):
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=300)
    assert pc == DONE, hex(pc)
    return r["a0"] & M


def call_inject124(entry, v):
    mem = {}
    wr(mem, P124, S124)
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {S124, DONE}
    pc = entry
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=500)
        guard += 1; assert guard < 10
        if pc == DONE:
            return regs["a0"] & M
        if pc == S124:
            regs["a0"] = v & M
            pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))


random.seed(0x81aa)
n = 0
for _ in range(5000):
    # getters
    g = random.randrange(256)
    assert call_simple(0x81aa, {GP167 & M: g}) == g
    b5 = random.randrange(256)
    assert call_simple(0x81ee, {BED5 & M: b5}) == b5
    be = random.randrange(256)
    assert call_simple(0x81f8, {BEEA & M: be}) == be
    n += 3
    # converters
    v = random.choice([random.randrange(256), random.randrange(1 << 16), random.randrange(1 << 20)])
    exp_b0 = ((v * 10) & M) >> 4
    got_b0 = call_inject124(0x81b0, v)
    assert got_b0 == exp_b0, (v, got_b0, exp_b0)
    got_ca = call_inject124(0x81ca, v)
    exp_ca = (exp_b0 * 1000) & M
    assert got_ca == exp_ca, (v, got_ca, exp_ca)
    n += 2

res = {"cases": n,
       "0x81AA": "(uint8)gp[167]", "0x81EE": "(uint8)[0x2000BED5]", "0x81F8": "(uint8)[0x2000BEEA]",
       "0x81B0": "(provider+124()*10)>>4", "0x81CA": "0x81B0()*1000"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
