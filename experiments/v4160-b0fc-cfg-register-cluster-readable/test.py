import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
S72 = 0x40048; S128 = 0x40080; S556 = 0x4022C
STUB72 = 0xBEE0; STUB128 = 0xBEE2; STUB556 = 0xBEE4
CB = 0xb0d0
GP192 = GP + 192
BUF_B0BA = 0x2000BEE0


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


random.seed(0xb0fc)
n = 0

# ---- 0xB0BA ----
for _ in range(3000):
    mem = {}; wr(mem, S72, STUB72)
    pc, r, _ = run(0xb0ba, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE, STUB72}, limit=400)
    assert pc == STUB72 and (r["a0"] & M) == BUF_B0BA and (r["a1"] & M) == 0 and (r["a2"] & M) == 12
    n += 1

# ---- 0xB0D0(a1=flag) ----
for _ in range(15000):
    flag = random.randrange(256)
    slots = [random.randrange(256) for _ in range(3)]   # gp+193,194,195
    mem = {}
    for i, v in enumerate(slots):
        mem[(GP192 + 1 + i) & M] = v
    pc, r, _ = run(0xb0d0, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0, "a1": flag}, mem, stops={DONE}, limit=400)
    assert pc == DONE
    if not (flag & 1):
        assert (r["a0"] & M) == 0
        assert [mem.get((GP192 + 1 + i) & M) for i in range(3)] == slots
    else:
        assert (r["a0"] & M) == (flag ^ 1)
        exp = [(v + 1) if v <= 2 else v for v in slots]
        assert [mem.get((GP192 + 1 + i) & M) for i in range(3)] == exp, (slots, exp)
    n += 1

# ---- 0xB0FC ----
for _ in range(6000):
    H = random.randrange(256)
    mem = {}
    wr(mem, S72, STUB72); wr(mem, S128, STUB128); wr(mem, S556, STUB556)
    stops = {DONE, STUB72, STUB128, STUB556}
    pc, r, _ = run(0xb0fc, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops=stops, limit=3000)
    # 1: provider_read(&gp192, 0, 4)
    assert pc == STUB72 and (r["a0"] & M) == GP192 and (r["a1"] & M) == 0 and (r["a2"] & M) == 4, (pc, r["a0"])
    r["a0"] = 0
    pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=3000)
    # 2: provider_register(&0xB0D0)
    assert pc == STUB128 and (r["a0"] & M) == CB, (pc, r["a0"])
    assert [mem.get((GP192 + 1 + i) & M) for i in range(3)] == [3, 3, 3]
    r["a0"] = H
    pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=3000)
    # 3: provider_start(handle, 1, 1600) tail
    assert pc == STUB556 and (r["a0"] & M) == H and (r["a1"] & M) == 1 and (r["a2"] & M) == 1600, (pc, r["a0"], r["a1"], r["a2"])
    assert mem.get(GP192 & M) == H
    n += 1

res = {"cases": n,
       "0xB0BA": "tail provider[+72](0x2000BEE0, 0, 12)",
       "0xB0D0": "if !(flag&1) return 0; for i in gp+193..195: if <=2 ++; return flag^1",
       "0xB0FC": "provider[+72](&gp+192,0,4); gp+193..195=3; h=provider[+128](&0xB0D0); "
                 "gp+192=h; tail provider[+556](h, 1, 1600)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
