import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
IWDG = 0x40003000
GP84 = GP + 84
GP172 = GP + 172
GP175 = GP + 175
GP354 = GP + 354
A8202 = 0x8202
S8202 = 0xC8202
CONN = 0x20005000


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


# --- 0x9F4C ---
mem = {}
pc, r, _ = run(0x9f4c, {"sp": SP, "gp": GP, "ra": DONE}, mem, stops={DONE}, limit=500)
assert pc == DONE
assert rw(mem, IWDG + 0) == 0xCCCC, hex(rw(mem, IWDG))      # final key written
assert rw(mem, IWDG + 4) == 3
assert rw(mem, IWDG + 8) == 1500
n = 1

# --- 0x9F74 ---
mem = {GP175 & M: 0x77}
pc, r, _ = run(0x9f74, {"sp": SP, "gp": GP, "ra": DONE}, mem, stops={DONE}, limit=200)
assert pc == DONE and mem.get(GP175 & M, 0xAB) == 0
n += 1

# --- 0x9F7A ---
random.seed(0x9f7a)
for _ in range(20000):
    conn8 = random.randrange(256)
    state = random.choice([0, random.randrange(1, 1 << 32)])
    v354 = random.randrange(256)
    mem = {}
    wr(mem, GP84, CONN)
    mem[(CONN + 8) & M] = conn8
    mem[GP354 & M] = v354
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {S8202, DONE}
    # wire 0x8202 as a boundary: set no pointer (it's a direct jal to 0x8202 in code);
    # so stop at 0x8202 itself
    stops = {A8202, DONE}
    pc = 0x9f7a
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 10
        if pc == DONE:
            break
        if pc == A8202:
            regs["a0"] = state & M
            pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))
    got = mem.get(GP172 & M, 0xAB)
    if (conn8 & 16) == 0:
        exp = 0
    elif (state & M) != 0:
        exp = (v354 ^ 1) & 1
    else:
        exp = 0
    assert got == exp, (conn8, state, v354, got, exp)
    n += 1

res = {"cases": n,
       "0x9F4C": "IWDG @0x40003000: KR=0x5555; PR=3; RLR=1500; KR=0xAAAA; KR=0xCCCC",
       "0x9F74": "gp[175]=0",
       "0x9F7A": "conn=*(gp+84); if !(conn[8]&16) gp[172]=0; else s=0x8202(); gp[172]=s?((gp[354]^1)&1):0"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
