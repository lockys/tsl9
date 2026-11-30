import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
STATE_BYTE = 0x2000BEE1
GP84 = GP + 84
SLOT = GP + 192          # per-slot byte at SLOT + 1 + idx  (= gp[193+idx])
CONN = 0x20005000


def call(entry, a0, mem):
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": a0},
                   mem, stops={DONE}, limit=300)
    assert pc == DONE, hex(pc)
    return r["a0"] & M


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


# --- 0x8202 : global state byte getter ---
random.seed(0x8202)
n = 0
for _ in range(5000):
    v = random.randrange(256)
    mem = {STATE_BYTE & M: v}
    assert call(0x8202, 0, mem) == v
    n += 1

# --- 0x820C : clear slot byte if idx<=2 ---
for _ in range(5000):
    idx = random.randrange(8)
    mem = {}
    # seed all slot bytes non-zero
    for i in range(6):
        mem[(SLOT + 1 + i) & M] = random.randrange(1, 256)
    before = dict(mem)
    call(0x820c, idx, mem)
    for i in range(6):
        exp = 0 if (idx <= 2 and i == idx) else before[(SLOT + 1 + i) & M]
        assert mem.get((SLOT + 1 + i) & M, 0) == exp, (idx, i, mem.get((SLOT + 1 + i) & M))
    n += 1

# --- 0x821E : readiness check ---
for _ in range(10000):
    idx = random.randrange(8)
    flags = random.randrange(256)
    slotval = random.randrange(256)
    mem = {}
    wr(mem, GP84, CONN)                    # conn pointer
    mem[(CONN + 4) & M] = flags            # conn->flags4
    mem[(SLOT + 1 + (idx if idx < 6 else 0)) & M] = slotval
    got = call(0x821e, idx, mem)
    if flags & 8:
        exp = 0
    elif idx > 2:
        exp = 0
    else:
        exp = 1 if mem.get((SLOT + 1 + idx) & M, 0) < 3 else 0
    assert got == exp, (idx, flags, slotval, got, exp)
    n += 1

res = {"cases": n,
       "0x8202": "return (uint8)[0x2000BEE1]",
       "0x820C": "if idx<=2: gp[193+idx]=0",
       "0x821E": "conn=*(gp+84); if conn[4]&8 ->0; if idx>2 ->0; return gp[193+idx]<3"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
