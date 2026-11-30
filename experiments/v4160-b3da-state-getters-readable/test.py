import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
# (entry, addr, width)
GETTERS = [(0xb3da, 0x2000bef6, 2), (0xb3e4, 0x2000bef4, 1),
           (0xb3ee, 0x2000befa, 2), (0xb3f8, 0x2000bef8, 2)]


def drive(entry, addr, width, val):
    mem = {}
    for j in range(width):
        mem[addr + j] = (val >> (8 * j)) & 0xff
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE}, mem, stops={DONE}, limit=50)
    assert pc == DONE
    return r["a0"]


random.seed(0xb3da & 0xffff)
n = 0
for _ in range(20000):
    for entry, addr, width in GETTERS:
        val = random.randrange(1 << (8 * width))
        got = drive(entry, addr, width, val)
        assert got == val, (hex(entry), hex(addr), val, got)
        n += 1
res = {"cases": n, "getters": {hex(e): hex(a) for e, a, w in GETTERS}}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
