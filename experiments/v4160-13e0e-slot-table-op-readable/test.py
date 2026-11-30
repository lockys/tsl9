import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
TABLE = 0x2000c794
EMPTY = 0xFFFE


def drive(tb, ident, op):
    mem = {}
    for i, b in enumerate(tb):
        mem[TABLE + i] = b
    pc, r, _ = run(0x13e0e, {"sp": SP, "gp": GP, "ra": DONE, "a0": ident, "a1": op},
                   mem, stops={DONE}, limit=100)
    assert pc == DONE
    return [mem.get(TABLE + i, 0) for i in range(12)]


def model(tb, ident, op):
    t = list(tb)
    id0 = t[2] | (t[3] << 8); id1 = t[6] | (t[7] << 8)
    def setid(base, v):
        t[base + 2] = v & 0xff; t[base + 3] = (v >> 8) & 0xff
    if op == 2:
        if id0 == EMPTY:
            setid(0, ident); t[4] = 0; t[5] = 0
        elif id1 == EMPTY:
            setid(4, ident); t[8] = 0; t[9] = 0
        return t
    base = 0 if id0 == ident else (4 if id1 == ident else None)
    if base is None:
        return t
    if op == 1:
        t[base + 4] = 1; t[base + 5] = 0
    else:   # op 0 remove
        setid(base, EMPTY); t[base + 4] = 0; t[base + 5] = 0
    return t


random.seed(13014)
n = 0
for _ in range(20000):
    tb = [random.randrange(256) for _ in range(12)]
    # sometimes make a slot empty, sometimes make ids collide with query
    if random.random() < 0.4:
        tb[2], tb[3] = 0xFE, 0xFF
    if random.random() < 0.4:
        tb[6], tb[7] = 0xFE, 0xFF
    id0 = tb[2] | (tb[3] << 8); id1 = tb[6] | (tb[7] << 8)
    op = random.randrange(3)
    pick = random.random()
    if pick < 0.35:
        ident = id0
    elif pick < 0.7:
        ident = id1
    else:
        ident = random.randrange(1 << 16)
    out = drive(tb, ident, op)
    exp = model(tb, ident, op)
    assert out == exp, (op, ident, id0, id1, out, exp)
    n += 1
res = {"cases": n, "ops": {"0": "remove", "1": "activate", "2": "insert"}}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
