import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
FLAG = 0x2000c794

random.seed(1333)
n = 0
for _ in range(20000):
    mem = {}
    # seed the flag and neighbours with random non-zero values
    for off in range(-2, 3):
        mem[FLAG + off] = random.randrange(1, 256)
    before = {off: mem[FLAG + off] for off in range(-2, 3)}
    pc, r, _ = run(0x1333c, {"sp": SP, "gp": GP, "ra": DONE}, mem, stops={DONE}, limit=50)
    assert pc == DONE
    assert mem[FLAG] == 0, mem[FLAG]
    # neighbours untouched
    for off in (-2, -1, 1, 2):
        assert mem[FLAG + off] == before[off], (off, mem[FLAG + off], before[off])
    n += 1
res = {"cases": n, "cleared": "0x2000C794"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
