import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP84 = GP + 84
GP172 = GP + 172; GP173 = GP + 173; GP174 = GP + 174; GP354 = GP + 354
CONN = 0x20005000
A17320 = 0x17320; A8202 = 0x8202; A9124 = 0x9124; A9F7A = 0x9f7a; A9FC8 = 0x9fc8
CB_9F7A = 0x9f7a


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def drive(entry, a0, mem, stops, state_ret=0):
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": a0}
    pc = entry
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops | {DONE, A8202}, limit=2000)
        guard += 1; assert guard < 20
        if pc == DONE:
            return ("ret", regs["a0"] & M), events
        if pc == A8202:
            regs["a0"] = state_ret & M; pc = regs["ra"]
            continue
        # a terminal tail target
        return ("tail", pc, dict(regs)), events


random.seed(0x9fc8)
n = 0

# --- 0x9FC2 getter ---
for _ in range(3000):
    v = random.randrange(256)
    r, _ = drive(0x9fc2, 0, {GP172 & M: v}, stops=set())
    assert r == ("ret", v)
    n += 1

# --- 0x9FB2 ---
for _ in range(5000):
    f = random.choice([0, random.randrange(1, 256)])
    mem = {GP174 & M: f}
    r, _ = drive(0x9fb2, 0, mem, stops={A17320})
    if f == 0:
        assert r[0] == "ret"
        assert mem.get(GP174 & M, 0) == f
    else:
        assert r[0] == "tail" and r[1] == A17320
        assert mem.get(GP174 & M, 0xAB) == 0
    n += 1

# --- 0x9FC8 ---
for _ in range(10000):
    conn8 = random.randrange(256)
    state = random.choice([0, random.randrange(1, 1 << 32)])
    v354 = random.choice([0, random.randrange(1, 256)])
    mem = {}
    wr(mem, GP84, CONN); mem[(CONN + 8) & M] = conn8
    mem[GP354 & M] = v354; mem[GP172 & M] = 0x55
    r, _ = drive(0x9fc8, 0, mem, stops={A9124}, state_ret=state)
    assert mem.get(GP172 & M, 0xAB) == 0          # always cleared
    arm = (conn8 & 16) and (state & M) != 0 and v354 == 0
    if arm:
        assert r[0] == "tail" and r[1] == A9124
        g = r[2]
        assert g["a0"] & M == CB_9F7A and g["a1"] & M == 0
        assert g["a2"] & M == 10000 and g["a3"] & M == 0
    else:
        assert r[0] == "ret"
    n += 1

# --- 0xA00C ---
for _ in range(10000):
    v = random.choice([random.randrange(0, 25), 24, 25, random.randrange(0, 256)])
    c173 = random.choice([0, random.randrange(1, 256)])
    # 0xA00C may tail to 0x9FC8; stop there (don't execute)
    mem = {GP173 & M: c173}
    r, _ = drive(0xa00c, v, mem, stops={A9FC8})
    if v > 24:
        if c173 == 0:
            assert r[0] == "tail" and r[1] == A9FC8
        else:
            assert r[0] == "ret"
            assert mem.get(GP173 & M, 0) == c173
    else:
        exp = c173 - 1 if c173 != 0 else 0
        assert r[0] == "ret"
        assert mem.get(GP173 & M, 0) == exp, (v, c173, mem.get(GP173 & M))
    n += 1

# --- 0xA024 ---
for _ in range(3000):
    mem = {GP173 & M: random.randrange(256)}
    r, _ = drive(0xa024, 0, mem, stops={A9F7A})
    assert r[0] == "tail" and r[1] == A9F7A
    assert mem.get(GP173 & M, 0) == 25
    n += 1

res = {"cases": n,
       "0x9FB2": "if gp[174]: gp[174]=0; tail 0x17320",
       "0x9FC2": "return gp[172]",
       "0x9FC8": "gp[172]=0; if conn[8]&16 && 0x8202() && gp[354]==0: tail 0x9124(0x9F7A,0,10000,0)",
       "0xA00C": "v>24: if gp[173]==0 tail 0x9FC8; else v<=24: if gp[173] gp[173]--",
       "0xA024": "gp[173]=25; tail 0x9F7A"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
