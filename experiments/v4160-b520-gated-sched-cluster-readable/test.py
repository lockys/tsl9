import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP84 = GP + 84
GP357 = GP + 357
BEED = 0x2000BEED
CONN = 0x20005000
AF65C = 0xf65c; AD3E8 = 0xd3e8; A9124 = 0x9124; A9792 = 0x9792
CB_B29A = 0xb29a


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def run_b520(conn96, gp357, r1, r2):
    mem = {}
    wr(mem, GP84, CONN)
    mem[(CONN + 96) & M] = conn96 & 0xff
    mem[GP357 & M] = gp357 & 0xff
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {AF65C, AD3E8, A9124, DONE}
    pc = 0xb520
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 15
        if pc == DONE:
            return ("ret",), events
        if pc == AF65C:
            events.append("f65c"); regs["a0"] = r1 & M; pc = regs["ra"]
        elif pc == AD3E8:
            events.append("d3e8"); regs["a0"] = r2 & M; pc = regs["ra"]
        elif pc == A9124:
            return ("sched", regs["a0"] & M, regs["a1"] & M, regs["a2"] & M, regs["a3"] & M), events
        else:
            raise AssertionError(hex(pc))


random.seed(0xb520)
n = 0
for _ in range(30000):
    conn96 = random.randrange(256)
    gp357 = random.choice([0, 1, 2, 3, 4, 5, random.randrange(256)])
    r1 = random.choice([0, random.randrange(1, 256)])
    r2 = random.choice([0, random.randrange(1, 256)])
    term, events = run_b520(conn96, gp357, r1, r2)
    gate1 = (conn96 & 0xC0) != 0
    gate2 = ((gp357 - 1) & 0xFF) <= 3
    if not gate1 or not gate2:
        assert term == ("ret",) and events == []
    elif (r1 & M) != 0:
        assert term == ("ret",) and events == ["f65c"]
    elif (r2 & M) != 0:
        assert term == ("ret",) and events == ["f65c", "d3e8"]
    else:
        assert term == ("sched", CB_B29A, 0, 3000, 0) and events == ["f65c", "d3e8"], (term, events)
    n += 1

# --- 0xB572 ---
for _ in range(5000):
    flag = random.choice([0, random.randrange(1, 256)])
    mem = {}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": flag}
    pc, regs, _ = run(0xb572, regs, mem, stops={A9792, DONE}, limit=300)
    assert pc == A9792, hex(pc)   # tail
    assert mem.get(BEED & M) == (1 if flag else 2)
    n += 1

# --- 0xB584 ---
for _ in range(5000):
    v = random.randrange(256)
    pc, r, _ = run(0xb584, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {BEED & M: v}, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == (1 if v == 1 else 0)
    n += 1

res = {"cases": n,
       "0xB520": "if (conn[96]&0xC0) && (gp[357]-1)&0xFF<=3 && f65c()==0 && d3e8()==0: "
                 "tail sched(0xB29A, 0, 3000, 0)",
       "0xB572": "[0x2000BEED] = flag ? 1 : 2; tail 0x9792()",
       "0xB584": "[0x2000BEED] == 1 ? 1 : 0"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
