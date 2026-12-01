import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
ALLOC = 0x9410; HOOK = 0x93aa
PP = 0x2000BECC


def rd(mem, a, n):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(n))


TBL_954E = {0: 870, 2: 100, 4: 0, 6: 730, 8: 100, 10: 0, 12: 580, 14: 100,
            16: 100, 18: 580, 20: 100, 22: 100, 24: 580, 26: 100, 28: 0, 30: 0}
TBL_96A2 = {0: 523, 2: 50, 4: 0, 6: 587, 8: 50, 10: 0, 12: 659, 14: 50,
            16: 0, 18: 698, 20: 50, 22: 0, 24: 784, 26: 50, 28: 0, 30: 880,
            32: 50, 34: 0, 36: 988, 38: 100, 40: 0, 42: 0}


def drive(entry, size, P):
    mem = {}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {DONE, ALLOC, HOOK}
    pc, r, _ = run(entry, regs, mem, stops=stops, limit=2000)
    assert pc == ALLOC and (r["a0"] & M) == size, (pc, r["a0"], size)
    r["a0"] = P
    pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=2000)
    return pc, mem


random.seed(0x954e)
n = 0
for entry, size, tbl, base in ((0x954e, 6, TBL_954E, 0x2000CB00),
                               (0x96a2, 8, TBL_96A2, 0x2000CC00)):
    for _ in range(3000):
        if random.random() < 0.2:
            pc, mem = drive(entry, size, 0)
            assert pc == DONE and rd(mem, PP, 4) == 0
        else:
            pc, mem = drive(entry, size, base)
            assert pc == HOOK, pc
            assert rd(mem, PP, 4) == (base & M)
            for off, val in tbl.items():
                assert rd(mem, base + off, 2) == val, (hex(entry), off, rd(mem, base + off, 2), val)
        n += 1

res = {"cases": n,
       "0x954E": "p=alloc_9410(6); [0x2000BECC]=p; if p: fill 16 halfwords; tail 0x93AA",
       "0x96A2": "p=alloc_9410(8); [0x2000BECC]=p; if p: fill 22 halfwords; tail 0x93AA",
       "note": "both write the shared profile pointer slot 0x2000BECC (also used by 0x9508)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
