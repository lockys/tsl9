import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
JOIN = 0xa254          # join after the branch-class update, before the value/selector stage
CONN = 0x2000D400; GP180 = GP + 180


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def drive(c4, prev):
    mem = {GP180 & M: prev}
    wr(mem, GP + 84, CONN)
    mem[(CONN + 4) & M] = c4
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    pc, r, _ = run(0xa234, regs, mem, stops={JOIN, DONE}, limit=400)
    return pc, mem.get(GP180 & M)


def model(c4, prev):
    cls = (c4 >> 6) & 3
    if cls == 0: return 0
    if cls == 1: return 1
    if cls == 2: return 1 if prev == 0 else 0
    return 3


random.seed(0xa234)
n = 0
for _ in range(20000):
    c4 = random.randrange(256)
    prev = random.randrange(256)
    pc, got = drive(c4, prev)
    assert pc == JOIN, (c4, prev, hex(pc))
    assert got == model(c4, prev), (c4, prev, got, model(c4, prev))
    n += 1

res = {"cases": n,
       "scope": "DND branch-class update from connection 0xA234..0xA294 (in 0xA204 handler)",
       "mapping": "cls=conn[4]>>6; branch[gp+180] = {0:0,1:1,2:toggle,3:3}[cls]",
       "note": "TSL9-internal DND state from link byte; NOT a decoded Tesla CAN signal"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
