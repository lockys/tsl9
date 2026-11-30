import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
G_GET = 0x2000BF44   # auipc(0xd052) - 270
G_REC = 0x2000BF38   # auipc(0xd05c) - 292
STOPS = {DONE}


def call(entry, a0, a1, a2, mem):
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": a0, "a1": a1, "a2": a2}, mem, stops={DONE}, limit=40)
    assert pc == DONE, hex(pc)
    return r["a0"] & M, mem


random.seed(0xd052 & 0xffff)
n = 0
for _ in range(20000):
    v = random.randrange(256)
    r, _ = call(0xd052, 0, 0, 0, {G_GET: v})
    assert r == v, (v, r)

    a0 = random.randrange(256); a1 = random.randrange(256); a2 = random.randrange(256)
    _, mem = call(0xd05c, a0, a1, a2, {})
    assert mem.get(G_REC + 0, None) == 1, mem.get(G_REC)
    assert mem.get(G_REC + 1, None) == (a0 & 0xff)
    assert mem.get(G_REC + 2, None) == ((-a2) & 0xff)
    assert mem.get(G_REC + 3, None) == (a1 & 0xff)
    n += 1

res = {"cases": n,
       "0xD052": "return [0x2000BF44]",
       "0xD05C": "[0x2000BF38]={1, a0, (-a2)&0xff, a1}  (command record)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
