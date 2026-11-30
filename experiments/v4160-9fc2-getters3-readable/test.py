import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP172 = GP + 172
G_ABF2 = 0x2000BEE0   # auipc(0xabf2) + 750
G_ABFC = 0x2000C268   # auipc(0xabfc) + 1644 (halfword; returns high byte)
STOPS = {DONE}


def call(entry, mem):
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=40)
    assert pc == DONE, hex(pc)
    return r["a0"] & M


random.seed(0x9fc2 & 0xffff)
n = 0
for _ in range(20000):
    v1 = random.randrange(256); v2 = random.randrange(256); hw = random.randrange(1 << 16)
    assert call(0x9fc2, {GP172: v1}) == v1
    assert call(0xabf2, {G_ABF2: v2}) == v2
    mem = {G_ABFC: hw & 0xff, G_ABFC + 1: (hw >> 8) & 0xff}
    assert call(0xabfc, mem) == ((hw >> 8) & 1), (hw, call(0xabfc, dict(mem)))
    n += 1

res = {"cases": n,
       "0x9FC2": "return gp[172]",
       "0xABF2": "return [0x2000BEE0]",
       "0xABFC": "return bit 8 of [0x2000C268].halfword"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
