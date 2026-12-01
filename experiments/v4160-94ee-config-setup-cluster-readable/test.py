import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
ALLOC = 0x9410; HOOK = 0x93aa
B4 = 0x2000BEC0; B8 = 0x2000BEC4; B12 = 0x2000BEC8; PP = 0x2000BECC
CONT = 0xBEE0  # even continuation stub


def rd(mem, a, n):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(n))


random.seed(0x94ee)
n = 0

# ---------------- 0x94EE ----------------
for _ in range(10000):
    a1 = random.randrange(1 << 32); a2 = random.randrange(1 << 16)
    mem = {}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": CONT, "a1": a1, "a2": a2}
    pc, r, _ = run(0x94ee, regs, mem, stops={DONE, CONT}, limit=400)
    assert pc == CONT and (r["a0"] & M) == 0, (pc, r["a0"])
    assert rd(mem, B4, 1) == 1
    assert rd(mem, B8, 2) == (a2 & 0xffff)
    assert rd(mem, B12, 4) == a1
    n += 1

# ---------------- 0x9508 ----------------
EXP = {0: 435, 6: 435, 2: 80, 4: 80, 8: 130, 10: 0, 12: 0}
for _ in range(6000):
    pnull = random.random() < 0.2
    P = 0 if pnull else 0x2000CA00
    mem = {}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {DONE, ALLOC, HOOK}
    pc, r, _ = run(0x9508, regs, mem, stops=stops, limit=1000)
    # first boundary: allocator
    assert pc == ALLOC and (r["a0"] & M) == 3, (pc, r["a0"])
    r["a0"] = P
    pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=1000)
    assert rd(mem, PP, 4) == (P & M)
    if P == 0:
        assert pc == DONE
    else:
        assert pc == HOOK, pc
        for off, val in EXP.items():
            assert rd(mem, P + off, 2) == val, (off, rd(mem, P + off, 2), val)
    n += 1

res = {"cases": n,
       "0x94EE": "[0x2000BEC0]=1; [0x2000BEC4]=a2(h); [0x2000BEC8]=a1(w); a0=0; tail (*a0cont)()",
       "0x9508": "p=alloc_9410(3); [0x2000BECC]=p; if p: p[0]=p[6]=435, p[2]=p[4]=80, "
                 "p[8]=130, p[10]=p[12]=0; tail 0x93AA"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
