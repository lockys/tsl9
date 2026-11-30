import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BEFD = 0x2000BEFD
BF0C = 0x2000BF0C
BF0D = 0x2000BF0D
BF10 = 0x2000BF10
BF11 = 0x2000BF11
BF13 = 0x2000BF13
AD052 = 0xd052
A171DE = 0x171de


def call(entry, a0, mem):
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": a0}, mem, stops={DONE}, limit=300)
    assert pc == DONE
    return r["a0"] & M


random.seed(0xbd0a)
n = 0
for _ in range(5000):
    # 0xBD3A
    mem = {}; call(0xbd3a, 0, mem)
    assert mem.get(BF0D & M) == 12
    # 0xBD46 / 0xBD50 addr getters
    assert call(0xbd46, 0, {}) == BF11
    assert call(0xbd50, 0, {}) == BF10
    # 0xBD5A / 0xBD64
    v = random.randrange(1 << 16); mem = {}; call(0xbd5a, v, mem)
    assert mem.get(BF13 & M) == (v & 0xff)
    v2 = random.randrange(256)
    assert call(0xbd64, 0, {BF13 & M: v2}) == v2
    n += 5

# --- 0xBD0A ---
for _ in range(20000):
    v = random.randrange(256)
    befd = random.choice([v, random.randrange(256)])
    r = random.choice([0, 1, 2, 3, random.randrange(256)])
    mem = {BEFD & M: befd, BF0C & M: random.randrange(256)}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": v}
    stops = {AD052, A171DE, DONE}
    pc = 0xbd0a
    calls = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 10
        if pc == DONE:
            break
        if pc == AD052:
            calls.append("d052"); regs["a0"] = r & M; pc = regs["ra"]
        elif pc == A171DE:
            calls.append(("171de", regs["a0"] & M)); regs["a0"] = 0; pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))
    bf0c0 = mem.get(BF0C & M)
    if befd == v:
        assert calls == []
    elif r == 2:
        assert calls == ["d052"]
    else:
        assert calls == ["d052", ("171de", r & M)], calls
        assert mem.get(BF0C & M) == 15
    n += 1

res = {"cases": n,
       "0xBD3A": "[0x2000BF0D]=12", "0xBD46": "&[0x2000BF11]", "0xBD50": "&[0x2000BF10]",
       "0xBD5A": "[0x2000BF13]=v", "0xBD64": "(uint8)[0x2000BF13]",
       "0xBD0A": "if [0x2000BEFD]==v ret; r=0xD052(); if r==2 ret; 0x171DE(r); [0x2000BF0C]=15"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
