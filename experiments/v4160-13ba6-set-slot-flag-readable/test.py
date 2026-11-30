import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
TABLE = 0x2000c794


def drive(tb, ident, val):
    mem = {}
    for i, b in enumerate(tb):
        mem[TABLE + i] = b
    pc, r, _ = run(0x13ba6, {"sp": SP, "gp": GP, "ra": DONE, "a0": ident, "a1": val},
                   mem, stops={DONE}, limit=100)
    assert pc == DONE
    return [mem.get(TABLE + i, 0) for i in range(12)]


random.seed(13106)
n = 0
for _ in range(20000):
    tb = [random.randrange(256) for _ in range(12)]
    id0 = tb[2] | (tb[3] << 8); id1 = tb[6] | (tb[7] << 8)
    # sometimes query a matching id
    pick = random.random()
    if pick < 0.4:
        ident = id0
    elif pick < 0.8:
        ident = id1
    else:
        ident = random.randrange(1 << 16)
    val = random.randrange(256)
    out = drive(tb, ident, val)
    exp = list(tb)
    if ident == id0:
        exp[5] = val
    elif ident == id1:
        exp[9] = val
    assert out == exp, (ident, id0, id1, out, exp)
    n += 1
res = {"cases": n, "flag_offsets": [5, 9]}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
