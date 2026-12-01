import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
QUERY = 0x8202; DISP = 0xd05c; LATCH = 0xb6ea; PROV56 = 0x40000 + 56
STUB = 0xBEE0
CONN = 0x2000D600
A172, A174, A178, A179, A180 = GP+172, GP+174, GP+178, GP+179, GP+180


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def drive(raw, gate, count0, branch0, value0, blocked, c4, c9, rnd, q):
    mem = {A172 & M: gate, A174 & M: blocked, A178 & M: value0, A179 & M: count0, A180 & M: branch0}
    wr(mem, GP + 84, CONN); mem[(CONN + 4) & M] = c4; mem[(CONN + 9) & M] = c9
    wr(mem, PROV56, STUB)
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": raw}
    stops = {QUERY, DISP, LATCH, STUB, DONE}
    pc, r, _ = run(0xa204, regs, mem, stops=stops, limit=4000)
    args = None
    while pc in (QUERY, STUB):
        if pc == QUERY:
            r["a0"] = q
        else:
            r["a0"] = rnd
        pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=4000)
    if pc == DISP:
        args = (r["a0"] & M, r["a1"] & M, r["a2"] & M)
    elif pc == LATCH:
        args = (r["a0"] & M,)
    return pc, args, (mem.get(A178 & M), mem.get(A179 & M), mem.get(A180 & M))


def model(raw, gate, count0, branch0, value0, blocked, c4, c9, rnd, q):
    value, count, branch = value0, count0, branch0
    if gate != 0:
        if raw == 0: return ('ret', None, (value, count, branch))
        if q == 0:   return ('ret', None, (value, count, branch))
        return ('disp', (3, 1, 0), (value, count, branch))
    if raw == 0:
        if count == 0: return ('ret', None, (value, count, branch))
        count = (count - 1) & 0xff
        if count != 0: return ('ret', None, (value, count, branch))
        value = 1 if value == 0 else 0
    else:
        if count != 0: return ('ret', None, (value, count, branch))
        count = raw & 0xff
        cls = (c4 >> 6) & 3
        branch = [0, 1, (1 if branch == 0 else 0), 3][cls]
        sub = c9 & 3
        if sub == 0: value = 0
        elif sub == 1: value = 1
        elif sub == 2: pass
        else: value = rnd & 1
    if branch == 0:
        if blocked: return ('ret', None, (value, count, branch))
        request = 3 if value else 1
    elif branch == 3:
        request = 10 if value else 12
    else:
        request = 11 if value else 9
    return ('latch', (request,), (value, count, branch))


random.seed(0xa204)
n = 0
for _ in range(120000):
    raw = random.choice([0, 0, random.randrange(256)])
    gate = random.choice([0, 0, 0, random.randrange(1, 256)])
    count0 = random.choice([0, 1, random.randrange(256)])
    branch0 = random.choice([0, 1, 2, 3, random.randrange(256)])
    value0 = random.randrange(256)
    blocked = random.choice([0, 0, random.randrange(1, 256)])
    c4 = random.randrange(256); c9 = random.randrange(256)
    rnd = random.randrange(256); q = random.randrange(2)
    pc, args, st = drive(raw, gate, count0, branch0, value0, blocked, c4, c9, rnd, q)
    kind, eargs, est = model(raw, gate, count0, branch0, value0, blocked, c4, c9, rnd, q)
    # end pc
    endmap = {'ret': DONE, 'disp': DISP, 'latch': LATCH}
    assert pc == endmap[kind], (kind, hex(pc), (raw, gate, count0, branch0, value0, blocked, c4, c9, q))
    if kind != 'ret':
        assert args == eargs, (kind, args, eargs)
    # final state bytes
    assert st == est, (st, est, (raw, gate, count0, branch0, value0, blocked, c4, c9, rnd, q))
    n += 1

res = {"cases": n,
       "scope": "complete DND handler 0xA204 (gate head + count path + class/value updates + selector)",
       "note": "TSL9-internal DND; NOT a decoded Tesla CAN signal"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
