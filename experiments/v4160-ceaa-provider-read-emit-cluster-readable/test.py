import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
SLOT72 = 0x40000 + 72
STUB_R = 0xBEE0
EBAC = 0xebac
BUF_CEAA = 0x2000BF24; BUF_CEC0 = 0x2000BF3C
REC = 0x2000D000


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


random.seed(0xceaa)
n = 0

# ---------------- 0xCEAA ----------------
for _ in range(6000):
    mem = {}
    wr(mem, SLOT72, STUB_R)
    pc, r, _ = run(0xceaa, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE, STUB_R}, limit=600)
    assert pc == STUB_R, pc
    assert (r["a0"] & M) == BUF_CEAA and (r["a1"] & M) == 0 and (r["a2"] & M) == 20, (r["a0"], r["a1"], r["a2"])
    n += 1

# ---------------- 0xCEC0 ----------------
for _ in range(8000):
    r4 = random.randrange(256)
    mem = {(REC + 4) & M: r4}
    pc, r, _ = run(0xcec0, {"sp": SP, "gp": GP, "ra": DONE, "a0": REC}, mem, stops={DONE, EBAC}, limit=600)
    assert pc == EBAC, pc
    exp_code = ((r4 >> 4) & 7) + 57
    assert (r["a0"] & M) == exp_code and (r["a1"] & M) == 57 and (r["a2"] & M) == BUF_CEC0, (r4, r["a0"], r["a1"], r["a2"])
    n += 1

res = {"cases": n,
       "0xCEAA": "tail provider[+72](0x2000BF24, 0, 20)",
       "0xCEC0": "tail 0xEBAC(((rec[4]>>4)&7)+57, 57, 0x2000BF3C)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
