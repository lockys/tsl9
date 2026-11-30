import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
A828C = 0x828c
A167A6 = 0x167a6
SLOT = 0x20005300
BUF = 0x20010000


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


# --- 0xECA8 ---
def run_eca8(slot0, val, code_a, code_b, a, b, enabled):
    mem = {SLOT & M: slot0 & 0xff}
    regs = {"sp": SP, "gp": GP, "ra": DONE,
            "a0": SLOT, "a1": val, "a2": code_a, "a3": code_b, "a4": a, "a5": b}
    stops = {A828C, A167A6, DONE}
    pc = 0xeca8
    disp = [None]
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 15
        if pc == DONE:
            return regs["a0"] & M, disp[0], mem.get(SLOT & M, 0)
        if pc == A828C:
            regs["a0"] = enabled & M; pc = regs["ra"]; continue
        if pc == A167A6:
            disp[0] = regs["a0"] & M; regs["a0"] = 0; pc = regs["ra"]; continue
        raise AssertionError(hex(pc))


def model_eca8(slot0, val, code_a, code_b, a, b, enabled):
    slot0 &= 0xff; v = val & 0xff
    if val != a and val != b:
        return 0, None, slot0
    if (enabled & M) == 0:
        return 0, None, v
    if slot0 == v:
        return 0, None, slot0
    code = code_a if val == a else code_b
    return enabled & M, code & M, v


random.seed(0xeca8)
n = 0
for _ in range(30000):
    a = random.choice([2, random.randrange(256)])
    b = random.choice([1, random.randrange(256)])
    val = random.choice([a, b, 1, 2, random.randrange(256)])
    slot0 = random.randrange(256)
    code_a = random.randrange(256); code_b = random.randrange(256)
    enabled = random.choice([0, 1])
    got = run_eca8(slot0, val, code_a, code_b, a, b, enabled)
    exp = model_eca8(slot0, val, code_a, code_b, a, b, enabled)
    assert got == exp, (slot0, val, code_a, code_b, a, b, enabled, got, exp)
    n += 1

# --- 0xED00 ---
def run_ed00(buf_bytes, skip):
    mem = {}
    for i, bb in enumerate(buf_bytes):
        mem[(BUF + i) & M] = bb & 0xff
    pc, regs, _ = run(0xed00, {"sp": SP, "gp": GP, "ra": DONE, "a0": BUF, "a1": skip},
                      mem, stops={DONE}, limit=5000)
    assert pc == DONE
    return regs["a0"] & M


def model_ed00(buf_bytes, skip):
    s = (buf_bytes[0] + buf_bytes[1]) & 0xFF
    length = buf_bytes[2]
    for i in range(length):
        if i != skip:
            s = (s + buf_bytes[3 + i]) & 0xFF
    return s


for _ in range(20000):
    length = random.randrange(0, 30)
    buf = [random.randrange(256) for _ in range(3 + length + 1)]
    buf[2] = length
    skip = random.choice([random.randrange(0, max(length, 1)), length, 255, random.randrange(256)])
    got = run_ed00(buf, skip)
    exp = model_ed00(buf, skip)
    assert got == exp, (buf, skip, got, exp)
    n += 1

res = {"cases": n,
       "0xECA8": "2-state field set+notify: if val not in {a,b} ret 0; enabled=0x828C(); if !enabled "
                 "*slot=val ret 0; if *slot==val ret 0; else *slot=val; 0x167A6(val==a?code_a:code_b); ret enabled",
       "0xED00": "checksum = (buf[0]+buf[1])&0xFF; for i<buf[2] if i!=skip sum+=buf[3+i]; ret sum&0xFF"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
