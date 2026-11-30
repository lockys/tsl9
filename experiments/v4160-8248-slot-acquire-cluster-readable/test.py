import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
B4 = 0x2000BFB4
B5 = 0x2000BFB5
SLOT = 0x20005200
D052 = 0xd052
A167A6 = 0x167a6


def call_simple(entry, mem):
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=200)
    assert pc == DONE, hex(pc)
    return r["a0"] & M


# --- getters 0x828C / 0x829E ---
random.seed(0x828c)
n = 0
for _ in range(5000):
    v = random.randrange(256)
    assert call_simple(0x828c, {B4 & M: v}) == (1 if v >= 4 else 0), v
    v2 = random.randrange(256)
    assert call_simple(0x829e, {B5 & M: v2}) == v2, v2
    n += 2


# --- slot acquire 0x8248 with boundary injection ---
def run_8248(value, lo, hi, slotflag, payload, retD):
    mem = {SLOT & M: slotflag & 0xff}
    regs = {"sp": SP, "gp": GP, "ra": DONE,
            "a0": value, "a1": lo, "a2": hi, "a3": SLOT, "a4": payload}
    stops = {D052, A167A6, DONE}
    pc = 0x8248
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=2000)
        guard += 1
        assert guard < 20
        if pc == DONE:
            return ("ret", mem.get(SLOT & M, 0), None)
        if pc == A167A6:
            return ("dispatch", mem.get(SLOT & M, 0), regs["a0"] & M)
        if pc == D052:
            regs["a0"] = retD & M
            pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))


def model(value, lo, hi, slotflag, payload, retD):
    held = slotflag & 0xff
    # unsigned comparisons
    if (value & M) < (lo & M) or (value & M) > (hi & M):
        return ("ret", 0 if held else held, None)
    if held:
        return ("ret", held, None)
    # acquire
    if (retD & M) == 4:
        return ("dispatch", 1, payload & M)
    return ("ret", 1, None)


random.seed(0x8248)
for _ in range(20000):
    lo = random.randrange(0, 100)
    hi = lo + random.randrange(0, 100)
    # value chosen to hit in-range and both out-of-range sides
    value = random.choice([random.randint(lo, hi) if hi >= lo else lo,
                           random.randrange(0, 200),
                           lo - 1 if lo > 0 else 0, hi + 1])
    slotflag = random.choice([0, random.randrange(1, 256)])
    payload = random.randrange(1 << 32)
    retD = random.choice([4, 0, 1, random.randrange(1 << 32)])
    got = run_8248(value, lo, hi, slotflag, payload, retD)
    exp = model(value, lo, hi, slotflag, payload, retD)
    assert got == exp, (value, lo, hi, slotflag, hex(payload), retD, got, exp)
    n += 1

res = {"cases": n,
       "0x8248": "range-guarded one-shot slot acquire: out-of-range releases held slot; "
                 "in-range & free -> set slot, check_d052()==4 -> tail dispatch_167a6(payload)",
       "0x828C": "[0x2000BFB4] >= 4 ? 1 : 0",
       "0x829E": "(uint8)[0x2000BFB5]"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
