import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
ADD = 0x9124; CFG = 0x9a24
CB = 0x9ad2; BSRR = 0x40010810
GP168 = GP + 168; CONN = 0x2000C900


def rd(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4))


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


random.seed(0x9b4e)
n = 0
for _ in range(20000):
    c3 = random.randrange(256)
    mem = {GP168 & M: random.randrange(256)}
    wr(mem, GP + 84, CONN)
    mem[(CONN + 3) & M] = c3
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {DONE, ADD, CFG}
    pc, r, _ = run(0x9b4e, regs, mem, stops=stops, limit=3000)
    hits = []
    while pc in (ADD, CFG):
        hits.append((pc, r["a0"] & M, r.get("a1", 0) & M, r.get("a2", 0) & M, r.get("a3", 0) & M))
        r["a0"] = 0
        pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=3000)
    assert pc == DONE, pc
    # [gp+168] cleared
    assert mem.get(GP168 & M) == 0
    # expected boundary sequence
    exp = []
    if c3 & 16:
        exp.append((ADD, CB, 0, 5000, 0))
    exp.append((CFG, 0x40010800, 2, 16, 0))
    assert hits == exp, (c3, hits, exp)
    # tail 0x9AF0 ran with [gp+168]==0 -> BSRR=2
    assert rd(mem, BSRR) == 2
    n += 1

res = {"cases": n,
       "0x9B4E": "[gp+168]=0; if conn[3]&16 sched_add(&0x9AD2,0,5000,0); "
                 "gpio_cfg_9a24(0x40010800,2,16); tail 0x9AF0 (set PA1)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
