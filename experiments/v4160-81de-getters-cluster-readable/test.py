import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP84 = GP + 84
G_1EE = 0x2000BED5   # auipc(0x81ee) - 793
G_1F8 = 0x2000BEEA   # auipc(0x81f8) - 782
G_202 = 0x2000BEE1   # auipc(0x8202) - 801
PTR = 0x20008800
STOPS = {DONE}


def call(entry, mem):
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=40)
    assert pc == DONE, hex(pc)
    return r["a0"] & M


random.seed(0x81de & 0xffff)
n = 0
for _ in range(20000):
    b5 = random.randrange(256)
    mem = {}
    for i in range(4):
        mem[(GP84 + i) & M] = (PTR >> (8 * i)) & 0xff
    mem[PTR + 5] = b5
    r = call(0x81de, dict(mem))
    assert r == ((b5 & 3) + 1), (b5, r)

    v1 = random.randrange(256); v2 = random.randrange(256); v3 = random.randrange(256)
    assert call(0x81ee, {G_1EE: v1}) == v1
    assert call(0x81f8, {G_1F8: v2}) == v2
    assert call(0x8202, {G_202: v3}) == v3
    n += 1

res = {"cases": n,
       "0x81DE": "return ((*(gp+84))[5] & 3) + 1",
       "0x81EE": "return [0x2000BED5]",
       "0x81F8": "return [0x2000BEEA]",
       "0x8202": "return [0x2000BEE1]"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
