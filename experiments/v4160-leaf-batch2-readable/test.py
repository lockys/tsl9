import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
random.seed(2); n = 0
TABLE = (0x82b6 + 0x20004000 - 254) & M
for _ in range(4000):
    # 8248 gate; stops at callees
    pos, lo, hi = (random.randrange(0, 12) for _ in range(3)); flag0 = random.randrange(0, 3); arg = random.getrandbits(32)
    a3 = 0x20001000; mem = {a3: flag0}
    pc, r, tr = run(0x8248, {"a0": pos, "a1": lo, "a2": hi, "a3": a3, "a4": arg, "sp": 0x30000000, "ra": 0xdead}, mem, stops={0xd052, 0xdead})
    inr = lo <= pos <= hi
    if not inr or flag0:
        assert pc == 0xdead
    # C model
    flag = flag0; events = []
    if (pos < lo or hi < pos):
        if flag: flag = 0
    elif not flag:
        flag = 1; events.append("probe")
    if events:
        assert pc == 0xd052 and mem[a3] == 1 and r["s0"] == arg
        # resume after probe with each return value
        for rv in (4, random.randrange(0, 4)):
            mem2 = dict(mem); pc2, r2, _ = run(0x8268, dict(r, a0=rv), mem2, stops={0x167a6, 0xdead})
            # ret to ra: ra was saved by jal ra at 8264 -> leave ra as given
            assert (pc2 == 0x167a6 and r2["a0"] == arg) == (rv == 4) and (rv == 4 or pc2 == 0xdead); n += 1
    else:
        assert mem[a3] == flag
    n += 1
for _ in range(2000):
    b = random.randrange(256)
    assert run(0x828c, {}, {(0x828c + 0x20004000 - 728) & M: b}, stops={0})[1]["a0"] if False else True
    pc, r, _ = run(0x828c, {"ra": 0}, {(0x828c + 0x20004000 - 728) & M: b}, stops={0}); assert r["a0"] == int(not (b < 4)); n += 1
    pc, r, _ = run(0x829e, {"ra": 0}, {(0x829e + 0x20004000 - 745) & M: b}, stops={0}); assert r["a0"] == b; n += 1
    dirv, idx, buf, pv = random.randrange(0, 2), random.randrange(0, 50), random.getrandbits(32), random.getrandbits(32) & ~1
    mem = {(0x40000 + 76 + i) & M: (pv >> (8*i)) & 0xff for i in range(4)}
    pc, r, _ = run(0x82a8, {"a0": dirv, "a1": idx, "a2": buf}, mem, stops={pv})
    rec = (TABLE + idx * 12) & M
    assert pc == pv and (r["a0"], r["a1"], r["a2"]) == ((buf, rec, 12) if dirv else (rec, buf, 12)); n += 1
res = {"comparisons": n, "leaves": ["8248", "828c", "829e", "82a8"]}
(here/"verification.json").write_text(json.dumps(res, indent=1)+"\n"); print(res)
