import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP84 = GP + 84; GP357 = GP + 357
BF25 = 0x2000BF25; BF26 = 0x2000BF26; BF27 = 0x2000BF27
BF2B = 0x2000BF2B; BF2C = 0x2000BF2C
CONN = 0x20005000
ACC8C = 0xcc8c; AF688 = 0xf688; A8202 = 0x8202; ACCC2 = 0xccc2


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


random.seed(0xccc2)
n = 0
# --- 0xCCC2 ---
for _ in range(15000):
    bf26 = random.choice([0, random.randrange(1, 256)])
    bf25 = random.choice([0, random.randrange(1, 256)])
    mem = {BF26 & M: bf26, BF25 & M: bf25}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {ACC8C, AF688, DONE}
    pc = 0xccc2
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 15
        if pc == DONE:
            term = ("ret",); break
        if pc == ACC8C:
            events.append(("cc8c", regs["a0"] & M, regs["a1"] & M)); regs["a0"] = 0; pc = regs["ra"]
        elif pc == AF688:
            term = ("f688", regs["a0"] & M, regs["a1"] & M); break
        else:
            raise AssertionError(hex(pc))
    if bf26 != 0:
        assert events == [("cc8c", 0, 0)] and term == ("f688", 0, 0)
    else:
        assert events == [] and term == ("ret",)
        assert mem.get(BF25 & M) == (0 if bf25 != 0 else bf25)
    n += 1

# --- 0xCCF6 ---
for _ in range(15000):
    r = random.choice([0, random.randrange(1, 256)])
    conn7 = random.randrange(256)
    gp357 = random.choice([0, 1, 4, random.randrange(256)])
    bf25 = random.randrange(256)
    mem = {(CONN + 7) & M: conn7, GP357 & M: gp357 & 0xff, BF25 & M: bf25}
    wr(mem, GP84, CONN)
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {A8202, ACCC2, DONE}
    pc = 0xccf6
    term = None
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 15
        if pc == DONE:
            term = ("ret",); break
        if pc == A8202:
            regs["a0"] = r & M; pc = regs["ra"]
        elif pc == ACCC2:
            term = ("ccc2",); break
        else:
            raise AssertionError(hex(pc))
    if r == 0:
        assert term == ("ccc2",)
    else:
        assert term == ("ret",)
        toggle = (conn7 & 0x30) == 0x10 and ((gp357 - 1) & 0xFF) <= 3
        assert mem.get(BF25 & M) == ((bf25 ^ 1) & 0xff if toggle else bf25)
    n += 1

# --- getters/setter ---
for _ in range(5000):
    v = random.randrange(256)
    pc, rr, _ = run(0xcd44, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {BF26 & M: v}, stops={DONE}, limit=200)
    assert (rr["a0"] & M) == v
    v2 = random.randrange(256)
    pc, rr, _ = run(0xcd4e, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {BF27 & M: v2}, stops={DONE}, limit=200)
    assert (rr["a0"] & M) == v2
    a0 = random.randrange(1 << 16); a1 = random.randrange(1 << 16)
    mem = {}
    run(0xcd58, {"sp": SP, "gp": GP, "ra": DONE, "a0": a0, "a1": a1}, mem, stops={DONE}, limit=200)
    assert mem.get(BF2B & M) == (a0 & 0xff) and mem.get(BF2C & M) == (a1 & 0xff)
    n += 3

res = {"cases": n,
       "0xCCC2": "if [0x2000BF26] cc8c(0,0)+tail f688(0,0); elif [0x2000BF25] [0x2000BF25]=0",
       "0xCCF6": "if 8202()==0 tail ccc2(); elif (conn[7]&0x30)==0x10 && (gp[357]-1)&0xFF<=3 [0x2000BF25]^=1",
       "0xCD44": "(uint8)[0x2000BF26]", "0xCD4E": "(uint8)[0x2000BF27]",
       "0xCD58": "[0x2000BF2B]=a0; [0x2000BF2C]=a1"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
