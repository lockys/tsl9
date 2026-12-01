import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
ALLOC = 0x9410; HOOK = 0x93aa
PP = 0x2000BECC

TBL_95BC = {0: 870, 2: 110, 4: 0, 6: 980, 8: 110, 10: 0, 12: 870, 14: 110, 16: 0, 18: 0}
TBL_960E = {0: 1165, 2: 130, 4: 0, 6: 1465, 8: 150, 10: 0, 12: 0}
TBL_973C = {0: 1165, 2: 450, 4: 255, 6: 1165, 8: 255, 10: 150, 12: 1165, 14: 255, 16: 0, 18: 0}


def rd(mem, a, n):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(n))


def drive(entry, size, P):
    mem = {}
    stops = {DONE, ALLOC, HOOK}
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops=stops, limit=2000)
    assert pc == ALLOC and (r["a0"] & M) == size, (pc, r["a0"], size)
    r["a0"] = P
    pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=2000)
    return pc, mem


random.seed(0x95bc)
n = 0
for entry, size, tbl, base in ((0x95bc, 4, TBL_95BC, 0x2000CB00),
                               (0x960e, 3, TBL_960E, 0x2000CC00),
                               (0x973c, 4, TBL_973C, 0x2000CD00)):
    for _ in range(3000):
        if random.random() < 0.2:
            pc, mem = drive(entry, size, 0)
            assert pc == DONE and rd(mem, PP, 4) == 0
        else:
            pc, mem = drive(entry, size, base)
            assert pc == HOOK, (hex(entry), pc)
            assert rd(mem, PP, 4) == (base & M)
            for off, val in tbl.items():
                assert rd(mem, base + off, 2) == val, (hex(entry), off, rd(mem, base + off, 2), val)
        n += 1

res = {"cases": n,
       "0x95BC": "alloc_9410(4); [0x2000BECC]=p; 10 halfwords; tail 0x93AA",
       "0x960E": "alloc_9410(3); [0x2000BECC]=p; 7 halfwords; tail 0x93AA",
       "0x973C": "alloc_9410(4); [0x2000BECC]=p; 10 halfwords; tail 0x93AA"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
