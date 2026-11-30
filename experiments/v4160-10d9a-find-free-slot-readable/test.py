import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
IDS = [0x2000bfee, 0x2000bffa, 0x2000c006]


def drive(vals):
    mem = {}
    for a, v in zip(IDS, vals):
        mem[a] = v & 0xff; mem[a + 1] = (v >> 8) & 0xff
    pc, r, _ = run(0x10d9a, {"sp": SP, "gp": GP, "ra": DONE}, mem, stops={DONE}, limit=60)
    assert pc == DONE
    return r["a0"]


def model(vals):
    for i, v in enumerate(vals):
        if v == 0xFFFE:
            return i
    return 3


random.seed(0x10d9a & 0xffff)
n = 0
for _ in range(40000):
    vals = [0xFFFE if random.random() < 0.4 else random.randrange(1 << 16) for _ in range(3)]
    got = drive(vals)
    assert got == model(vals), (vals, got)
    n += 1
res = {"cases": n, "slots": [hex(a) for a in IDS], "empty": "0xFFFE", "none": 3}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
