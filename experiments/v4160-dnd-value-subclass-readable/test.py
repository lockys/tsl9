import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
SELECT = 0xa26e           # join at the pending-request selector
PROV56 = 0x40000 + 56     # 0x40038
STUB = 0xBEE0
CONN = 0x2000D500; GP178 = GP + 178


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def drive(c9, prev, rnd):
    mem = {GP178 & M: prev}
    wr(mem, GP + 84, CONN)
    mem[(CONN + 9) & M] = c9
    wr(mem, PROV56, STUB)
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a4": CONN, "a0": 0}
    stops = {SELECT, STUB, DONE}
    pc, r, _ = run(0xa254, regs, mem, stops=stops, limit=600)
    if pc == STUB:
        r["a0"] = rnd
        pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=600)
    return pc, mem.get(GP178 & M)


def model(c9, prev, rnd):
    sub = c9 & 3
    if sub == 0: return 0
    if sub == 1: return 1
    if sub == 2: return prev
    return rnd & 1


random.seed(0xa254)
n = 0
for _ in range(30000):
    c9 = random.randrange(256)
    prev = random.randrange(256)
    rnd = random.randrange(256)
    pc, got = drive(c9, prev, rnd)
    assert pc == SELECT, (c9, prev, hex(pc))
    assert got == model(c9, prev, rnd), (c9, prev, rnd, got, model(c9, prev, rnd))
    n += 1

res = {"cases": n,
       "scope": "DND value sub-class update from connection 0xA254..0xA298 (in 0xA204 handler)",
       "mapping": "sub=conn[9]&3; value[gp+178] = {0:0,1:1,2:unchanged,3:provider_random_56()&1}[sub]",
       "note": "TSL9-internal DND state from link byte; NOT a decoded Tesla CAN signal"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
